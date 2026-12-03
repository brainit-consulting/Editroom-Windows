"""Local capture primitives. Only the interactive recorder starts a take."""
import array, threading, json, math, subprocess as sp, time, wave
from pathlib import Path
from datetime import datetime
from uuid import uuid4

HIDDEN = sp.CREATE_NO_WINDOW

def graph(target, cursor, fps):
    key, value = target
    if key not in ('hwnd','monitor_idx') or type(value)!=int or value < (key=='hwnd'):
        raise ValueError('Choose a window or monitor first.')
    if fps not in (30,60): raise ValueError('Choose 30 or 60 fps.')
    return (f'gfxcapture={key}={value}:capture_cursor={int(bool(cursor))}:display_border=1:'
            f'max_framerate={fps},hwdownload,format=bgra')

def preview(target,cursor):
    return sp.check_output(['ffmpeg','-loglevel','error','-filter_complex',
        graph(target,cursor,30)+',scale=360:202:force_original_aspect_ratio=decrease',
        '-frames:v','1','-c:v','png','-f','image2pipe','pipe:1'],
        creationflags=HIDDEN,timeout=5,stderr=sp.PIPE)

class Audio:
    def __init__(self,folder,system,mic):
        import pyaudiowpatch as pa
        self.host=pa.PyAudio()
        self.origin=time.monotonic()
        self.streams=[]
        self.levels={}
        self.paths=[]
        self.error=None
        try:
            if system:self.open(folder,'System',self.host.get_default_wasapi_loopback(),pa)
            if mic:self.open(folder,'Microphone',self.host.get_default_input_device_info(),pa)
        except Exception:
            self.close()
            raise

    def open(self,folder,name,device,pa):
        channels=int(device['maxInputChannels'])
        rate=int(device['defaultSampleRate'])
        path=folder/(name+'.wav')
        self.paths.append(path)
        out=wave.open(str(path),'wb')
        out.setparams((channels,2,rate,0,'NONE',''))
        self.levels[name]=0
        origin=self.origin
        def write(data,count,timing,status):
            try:
                # WASAPI can stop delivering packets during silence. Preserve that gap.
                missing=int((time.monotonic()-origin)*rate)-count-out.tell()
                if missing>rate//10 or (out.tell()==0 and missing>0):
                    while missing>0:
                        n=min(rate,missing)
                        out.writeframes(bytes(n*channels*2))
                        missing-=n
                out.writeframes(data)
                peak=max(map(abs,array.array('h',data)),default=0)
                self.levels[name]=max(0,min(100,100+40*math.log10(max(1,peak)/32768)))
                return None,pa.paContinue
            except Exception as exc:
                self.error=str(exc)
                return None,pa.paAbort
        try:
            stream=self.host.open(format=pa.paInt16,channels=channels,rate=rate,input=True,
                input_device_index=device['index'],frames_per_buffer=1024,stream_callback=write)
        except Exception:
            out.close()
            raise
        self.streams.append((stream,out))

    def close(self):
        for stream,out in self.streams:
            try:stream.close()
            finally:out.close()
        self.host.terminate()

class Take:
    def __init__(self,base,target,cursor=True,fps=30,system=False,mic=False,quality=20):
        self.src=graph(target,cursor,fps)+f',fps={fps},pad=ceil(iw/2)*2:ceil(ih/2)*2,format=yuv420p'
        self.folder=Path(base)/(datetime.now().strftime('Take-%Y%m%d-%H%M%S-')+uuid4().hex[:6])
        self.folder.mkdir(parents=True)
        self.system,self.mic,self.quality=system,mic,quality
        self.frame=None
        self.parts=[]
        self.markers=[]
        self.elapsed=0
        self.process=self.audio=None

    def start(self):
        if self.process is not None:raise RuntimeError('Already recording')
        self.part=self.folder/str(len(self.parts)+1)
        self.part.mkdir()
        self.audio=Audio(self.part,self.system,self.mic) if self.system or self.mic else None
        try:
            with (self.part/'capture.log').open('wb') as log:
                self.process=sp.Popen(['ffmpeg','-hide_banner','-loglevel','warning','-n',
                    '-filter_complex',self.src+',split=2[main][small];[small]fps=2,scale=360:202:force_original_aspect_ratio=decrease,pad=360:202:(ow-iw)/2:(oh-ih)/2,format=rgb24[preview]','-map','[main]','-c:v','libx264','-preset','veryfast','-crf',str(self.quality),
                    '-g','60','-cluster_time_limit','1000','-flush_packets','1',str(self.part/'video.mkv'),
                    '-map','[preview]','-c:v','rawvideo','-threads','1','-f','rawvideo','pipe:1'],
                    stdin=sp.PIPE,stdout=sp.PIPE,stderr=log,creationflags=HIDDEN)
            def drain(pipe):
                with pipe:
                    while True:
                        data=pipe.read(360*202*3)
                        if len(data)!=360*202*3:return
                        self.frame=b'P6\n360 202\n255\n'+data
            threading.Thread(target=drain,args=(self.process.stdout,),daemon=True).start()
            self.started=time.monotonic()
            self.audio_lead=self.started-self.audio.origin if self.audio else 0
        except Exception:
            if self.audio:self.audio.close()
            raise

    def position(self):
        return self.elapsed+(time.monotonic()-self.started if self.process else 0)

    def mark(self):
        if not self.process:raise RuntimeError('Start recording first')
        self.markers.append(round(self.position(),3))
        tmp=self.folder/'markers.tmp'
        tmp.write_text(json.dumps(self.markers),encoding='utf8')
        tmp.replace(self.folder/'markers.json')

    def pause(self):
        if not self.process:return
        proc,self.process=self.process,None
        try:
            if proc.poll() is None:
                try:proc.stdin.write(b'q\n');proc.stdin.flush()
                except BrokenPipeError:pass
                try:proc.wait(8)
                except sp.TimeoutExpired:
                    proc.kill();proc.wait()
                    raise RuntimeError('Capture stalled. Partial files were retained.')
        finally:
            proc.stdin.close()
            if self.audio:self.audio.close()
        if proc.returncode:raise RuntimeError((self.part/'capture.log').read_text(errors='replace')[-500:])
        if self.audio and self.audio.error:raise RuntimeError(self.audio.error)
        video=self.part/'video.mkv'
        duration=float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration',
            '-of','csv=p=0',str(video)],creationflags=HIDDEN))
        args=['ffmpeg','-v','error','-n','-i',str(video)]
        if self.audio:
            for path in self.audio.paths:args+=['-i',str(path)]
            mix=''.join(f'[{i+1}:a]' for i in range(len(self.audio.paths)))
            args+=['-filter_complex',mix+f'amix=inputs={len(self.audio.paths)},atrim=start={self.audio_lead:.6f},asetpts=PTS-STARTPTS,apad[a]',
                '-map','0:v','-map','[a]','-ac','2','-ar','48000','-c:a','aac']
        part=self.part/'finishing.mkv'
        sp.check_output(args+['-c:v','copy','-t',str(duration),str(part)],stderr=sp.STDOUT,creationflags=HIDDEN)
        completed=self.part/'part.mkv'
        part.rename(completed)
        self.parts.append(completed)
        self.elapsed+=duration
        (self.folder/'parts.txt').write_text(''.join("file '"+p.relative_to(self.folder).as_posix()+"'\n" for p in self.parts))

    def finish(self):
        self.pause()
        if not self.parts:raise RuntimeError('No complete recording segments.')
        output=self.folder/'Recording.mp4'
        tmp=self.folder/(uuid4().hex+'.mp4')
        sp.check_output(['ffmpeg','-v','error','-n','-f','concat','-i',str(self.folder/'parts.txt'),
            '-c','copy','-movflags','+faststart',str(tmp)],stderr=sp.STDOUT,creationflags=HIDDEN)
        tmp.rename(output)
        return output

def recover(folder):
    """Rebuild a new movie from consecutive completed segments without trusting a manifest."""
    import shutil
    folder=Path(folder)
    parts=[]
    while True:
        part=folder/str(len(parts)+1)/'part.mkv'
        if not part.is_file():break
        if part.resolve().parent.parent!=folder.resolve():raise ValueError('Keep segments inside the take folder.')
        parts.append(part)
    if not parts:raise ValueError('No completed segments starting at 1. Check numbered folders for playable video.mkv and audio WAV files.')
    out=folder/('Recovered-'+uuid4().hex[:8])
    out.mkdir()
    # Generate only numeric relative paths. Never execute a user-provided concat list.
    manifest=folder/(out.name+'.txt')
    manifest.write_text(''.join(f"file '{i}/part.mkv'\n" for i in range(1,len(parts)+1)),encoding='ascii')
    tmp=out/'checking.mp4'
    try:
        sp.check_output(['ffmpeg','-v','error','-xerror','-n','-f','concat','-safe','1','-i',str(manifest),
                         '-c','copy','-movflags','+faststart',str(tmp)],stderr=sp.STDOUT,creationflags=HIDDEN)
        sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(tmp),'-map','0:v:0','-map','0:a?',
                         '-f','null','-'],stderr=sp.STDOUT,creationflags=HIDDEN)
        marks=folder/'markers.json'
        if marks.is_file() and not marks.is_symlink():shutil.copyfile(marks,out/marks.name)
        result=out/'Recording.mp4'
        tmp.rename(result)
        return result
    finally:
        manifest.unlink(missing_ok=True)
