"""Local reference recordings. Nothing here registers a synthetic speaker."""
import array
import json
import math
import os
import shutil
import subprocess
import time
import tkinter as tk
import uuid
import wave
from datetime import datetime, timezone
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

MEDIA = Path(__file__).resolve().parent / 'guide'
LIMIT = 90
CONSENT = 'This is my own voice. I choose to save samples locally for possible future synthetic speech.'


def prompts():
    lines = (MEDIA / 'voice-script.md').read_text(encoding='utf-8-sig').split('## 4 ')[0].splitlines()
    result = {'Room tone / five seconds of quiet': ''}
    for i, line in enumerate(lines):
        if line.startswith('### '):
            name = line[4:]
            if name.startswith('Contrast'):
                for word in ('blue', 'desk'):
                    result['Contrast / stress ' + word] = lines[i+1]
            else:
                result[name] = '' if name.startswith('Make it personal') else lines[i+1]
    return result


def inspect(path, room=False):
    peak = loud = frames = quiet = longest = 0
    with wave.open(str(path)) as w:
        rate, channels = w.getframerate(), w.getnchannels()
        if w.getsampwidth() != 2 or w.getnframes() > LIMIT * rate:
            raise ValueError('Use a 16-bit PCM WAV up to 90 seconds long.')
        while data := w.readframes(rate // 10):
            samples = array.array('h', data)
            n = len(samples) // channels
            frames += n
            level = max(map(abs, samples), default=0)
            peak = max(peak, level)
            quiet = quiet + n if level < 330 else 0
            longest = max(longest, quiet)
            loud += sum(x*x for x in samples)
        if frames != w.getnframes() or frames < rate // 2:
            raise ValueError('Incomplete or very short recording. Record at least half a second.')
    db = lambda x: round(20 * math.log10(max(x, 1)/32768), 1)
    rms = db(math.sqrt(loud/(frames*channels)))
    warnings = []
    if peak >= 32760:
        warnings.append('Possible clipping. Lower microphone gain.')
    if room:
        if rms > -45:
            warnings.append('Room sounds loud. Try a quieter space.')
    else:
        if peak < 1040:
            warnings.append('Very quiet. Check the input and distance.')
        if longest >= 2*rate:
            warnings.append('Long quiet gap. Check the pauses.')
    return dict(seconds=round(frames/rate, 2), peak=db(peak), rms=rms, warnings=warnings)


def write(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf8')
    tmp.replace(path)


class Library:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.index = self.root/'takes.json'
        self.rows = json.loads(self.index.read_text(encoding='utf8')) if self.index.exists() else []
        for row in self.rows:
            if uuid.UUID(row['id']).hex != row['id']:
                raise ValueError('Invalid take identifier.')

    def path(self, row):
        return self.root/(row['id']+'.wav')

    def commit(self, rows):
        write(self.index, rows)
        self.rows = rows

    def add(self, source, cue, text, consent):
        if not consent:
            raise ValueError('Confirm permission for your own voice first.')
        row = dict(id=uuid.uuid4().hex, cue=cue, text=text.strip(), preferred=False,
                   consent=CONSENT, created=datetime.now(timezone.utc).isoformat(),
                   **inspect(source, cue.startswith('Room tone')))
        dest = self.path(row)
        try:
            shutil.copyfile(source, dest)
            self.commit(self.rows+[row])
        except Exception:
            dest.unlink(missing_ok=True)
            raise
        return row

    def update(self, row, text, prefer=False):
        if prefer and (row['cue'].startswith('Room tone') or not text.strip()):
            raise ValueError('Choose a spoken take and enter the exact words first.')
        rows = [dict(r) for r in self.rows]
        for r in rows:
            if prefer and r['cue']==row['cue']:
                r['preferred'] = r['id']==row['id']
            if r['id']==row['id']:
                r['text']=text.strip()
        self.commit(rows)

    def delete(self, row):
        self.path(row).unlink(missing_ok=True)
        self.commit([r for r in self.rows if r['id']!=row['id']])


class Capture:
    """Open only after Record. Limit duration even if the UI stalls."""
    def __init__(self, pa, host, device, path):
        self.stream = None
        self.error = ''
        self.peak = self.frames = 0
        self.rate = int(device['defaultSampleRate'])
        channels = min(2, int(device['maxInputChannels']))
        self.file = wave.open(str(path),'wb')
        self.file.setparams((channels,2,self.rate,0,'NONE',''))
        def receive(data,count,timing,status):
            try:
                if status:
                    raise RuntimeError('Audio input dropped samples. Check the microphone and retry.')
                n = min(count, LIMIT*self.rate-self.frames)
                data = data[:n*channels*2]
                self.file.writeframesraw(data)
                self.frames += n
                self.peak = max(self.peak, max(map(abs,array.array('h',data)),default=0))
                return None, pa.paComplete if self.frames>=LIMIT*self.rate else pa.paContinue
            except Exception as exc:
                self.error=str(exc)
                return None,pa.paAbort
        try:
            self.stream=host.open(format=pa.paInt16,channels=channels,rate=self.rate,input=True,
                                  input_device_index=device['index'],frames_per_buffer=1024,stream_callback=receive)
        except Exception:
            self.file.close()
            raise

    def close(self):
        try:
            self.stream.close()
        finally:
            self.file.close()
        if self.error:
            raise RuntimeError(self.error)

class Studio:
    def __init__(self, parent, root=None):
        import msvcrt
        root=Path(root or Path(os.environ['LOCALAPPDATA'])/'ReelChisel'/'My Voice')
        root.mkdir(parents=True,exist_ok=True)
        self.lock=(root/'studio.lock').open('a+b')
        self.lock.seek(0)
        try:
            msvcrt.locking(self.lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError as exc:
            self.lock.close()
            raise RuntimeError('Close the other Personal Voice Studio window first.') from exc
        try:
            self.lib=Library(root)
            self.lines=prompts()
        except Exception:
            self.lock.close()
            raise
        self.host=self.capture=self.player=self.current=None
        self.devices={}
        self.parent=parent
        w=self.w=tk.Toplevel(parent)
        w.title('Personal Voice Studio')
        w.transient(parent)
        w.protocol('WM_DELETE_WINDOW',lambda:self.run(self.close))
        w.bind('<Escape>',lambda _:self.run(self.close))
        w.bind('<F1>',lambda _:self.help())
        f=ttk.Frame(w,padding=14)
        f.pack(fill='both',expand=True)
        def bar():
            b=ttk.Frame(f)
            b.pack(fill='x',pady=3)
            return b
        self.controls=[]
        def button(b,name,fn):
            v=ttk.Button(b,text=name,command=lambda:self.run(fn))
            v.pack(side='left',padx=2)
            self.controls.append(v)
            return v
        b=bar()
        ttk.Label(b,text='My Voice   /   Record and compare',font=('Segoe UI',15,'bold')).pack(side='left',expand=True,anchor='w')
        button(b,'Help (F1)',self.help)
        button(b,'Close',self.close)
        ttk.Label(f,text='These are recordings. This version cannot generate new words in your voice. Kokoro stays available.').pack(anchor='w')
        self.permission=tk.BooleanVar(w,False)
        check=ttk.Checkbutton(f,text=CONSENT,variable=self.permission,command=self.state)
        check.pack(anchor='w',pady=6)
        self.controls.append(check)
        b=bar()
        ttk.Label(b,text='Microphone').pack(side='left')
        self.mic=ttk.Combobox(b,state='readonly',width=56)
        self.mic.pack(side='left',expand=True,fill='x',padx=6)
        button(b,'Refresh',self.scan)
        b=bar()
        self.cue=ttk.Combobox(b,state='readonly',values=list(self.lines),width=44)
        self.cue.pack(side='left',fill='x',expand=True)
        self.cue.current(1)
        self.cue.bind('<<ComboboxSelected>>',lambda _:self.run(self.change))
        button(b,'Next prompt',self.next)
        self.progress=ttk.Label(b)
        self.progress.pack(side='left',padx=6)
        self.prompt=ttk.Label(f,wraplength=660,font=('Segoe UI',14),padding=12,background='#172e3d',foreground='#ffffff')
        self.prompt.pack(fill='x',pady=4)
        b=bar()
        self.record=button(b,'Record',self.start)
        self.stop=button(b,'Stop',self.halt)
        self.load=button(b,'Import WAV',self.import_wav)
        self.meter=ttk.Progressbar(b,maximum=60)
        self.meter.pack(side='left',fill='x',expand=True,padx=8)
        self.clock=ttk.Label(b,text='Up to 90 seconds',width=23)
        self.clock.pack(side='left')
        self.list=tk.Listbox(f,height=4,exportselection=False)
        self.list.pack(fill='both',expand=True,pady=4)
        self.list.bind('<<ListboxSelect>>',lambda _:self.run(self.select))
        self.info=ttk.Label(f,wraplength=660)
        self.info.pack(anchor='w')
        ttk.Label(f,text='Exact words in the selected take   /   Correct any differences before choosing your favourite.').pack(anchor='w',pady=(5,0))
        self.text=tk.Text(f,height=3,width=78,wrap='word',undo=True)
        self.text.pack(fill='x')
        self.text.bind('<FocusOut>',lambda _:self.run(self.save))
        b=bar()
        self.actions=[button(b,n,fn) for n,fn in [('Listen',self.play),('Save words',self.save),
            ('Use as favourite',self.prefer),('Save WAV copy',self.export),('Delete take',self.delete)]]
        b=bar()
        self.draft=button(b,'Transcribe take',self.transcribe)
        self.level=button(b,'Check levels',self.levels)
        button(b,'Voice readiness',self.readiness)
        self.auto=tk.BooleanVar(w,False)
        self.toggle=ttk.Checkbutton(b,text='Draft after recording',variable=self.auto)
        self.toggle.pack(side='left')
        self.working=False
        self.note=ttk.Label(f,wraplength=670)
        self.note.pack(anchor='w',pady=4)
        self.refresh()
        self.scan()
        w.grab_set()

    def run(self,fn):
        try:
            fn()
        except Exception as exc:
            messagebox.showerror('My Voice',str(exc),parent=self.w)
        finally:
            if self.w.winfo_exists():self.state()

    def help(self):
        messagebox.showinfo('Personal Voice Studio',(MEDIA/'personal-voice.txt').read_text(encoding='utf8')+
                            '\n\nLocal folder\n'+str(self.lib.root),parent=self.w)

    def scan(self):
        self.devices={}
        self.mic.set('')
        try:
            import pyaudiowpatch as pa
            if self.host:self.host.terminate()
            self.host=None
            self.host=pa.PyAudio()
            api=self.host.get_host_api_info_by_type(pa.paWASAPI)
            for i in range(self.host.get_device_count()):
                d=self.host.get_device_info_by_index(i)
                if d['hostApi']==api['index'] and d['maxInputChannels'] and not d.get('isLoopbackDevice'):
                    key=f"{i}  {d['name']}"
                    self.devices[key]=d
                    if i==api['defaultInputDevice']:self.mic.set(key)
            if not self.devices:raise ValueError('No microphone found.')
            if not self.mic.get():self.mic.set(next(iter(self.devices)))
            self.note.config(text='Use headphones and a quiet room. Each recording saves a separate take on this PC.')
        except Exception as exc:
            self.note.config(text=f'{exc}   Check Windows microphone access, then Refresh. WAV import works without a microphone.')
        self.mic.configure(values=list(self.devices))
        self.state()

    def state(self):
        busy=self.capture is not None or self.working
        for v in self.controls:v.configure(state='disabled' if busy else 'normal')
        for v in (self.mic,self.cue):v.configure(state='disabled' if busy else 'readonly')
        self.list.configure(state='disabled' if busy else 'normal')
        self.text.configure(state='normal' if self.current and not busy else 'disabled')
        for v in self.actions:v.configure(state='normal' if self.current and not busy else 'disabled')
        allowed=self.permission.get() and not busy
        self.record.configure(state='normal' if allowed and self.devices else 'disabled')
        self.load.configure(state='normal' if allowed else 'disabled')
        self.stop.configure(state='normal' if self.capture or self.player else 'disabled')
        self.toggle.configure(state='normal' if allowed else 'disabled')
        for b in (self.draft,self.level):
            b.configure(state='normal' if allowed and self.current and self.cue.current()!=0 else 'disabled')

    def refresh(self,selected=None):
        self.name=self.cue.get()
        self.prompt.configure(text=self.lines[self.name] or ('Stay quiet for five seconds. This measures room noise.' if self.cue.current()==0 else 'Describe something you know well. Enter your exact words afterwards.'))
        self.progress.configure(text=f"{sum(r['preferred'] for r in self.lib.rows)} favourites")
        self.list.configure(state='normal')
        self.list.delete(0,'end')
        self.rows=[r for r in self.lib.rows if r['cue']==self.name]
        self.current=None
        for i,r in enumerate(self.rows):
            self.list.insert('end',f"Take {i+1}    {r['seconds']:.1f} s    {r['created'][:16].replace('T',' ')} UTC    "+
                             ('Review levels    ' if r['warnings'] else '')+('★ Favourite' if r['preferred'] else ''))
        if self.rows:
            i=next((i for i,r in enumerate(self.rows) if r['id']==selected),len(self.rows)-1)
            self.list.selection_set(i)
            self.list.see(i)
        self.select()

    def change(self):
        self.save()
        self.silence()
        self.refresh()

    def next(self):
        self.cue.current((self.cue.current()+1)%len(self.lines))
        self.change()

    def select(self):
        if self.capture:return
        self.save()
        self.silence()
        self.current=self.rows[self.list.curselection()[0]] if self.list.curselection() else None
        r=self.current
        self.text.configure(state='normal')
        self.text.delete('1.0','end')
        if r:self.text.insert('1.0',r['text'])
        self.info.configure(text=(f"Peak {r['peak']} dBFS    Average {r['rms']} dBFS    "+' '.join(r['warnings'])) if r else 'No takes here yet. Confirm permission above to record or import.')
        self.state()

    def save(self,prefer=False):
        if not self.current:return
        text=self.text.get('1.0','end-1c').strip()
        if prefer or text!=self.current['text']:
            self.lib.update(self.current,text,prefer)
            self.current['text']=text

    def prefer(self):
        self.save(True)
        self.refresh(self.current['id'])

    def start(self):
        import pyaudiowpatch as pa
        if not self.permission.get():return
        self.save()
        self.silence()
        self.tmp=self.lib.root/(uuid.uuid4().hex+'.partial.wav')
        try:self.capture=Capture(pa,self.host,self.devices[self.mic.get()],self.tmp)
        except Exception:
            self.tmp.unlink(missing_ok=True)
            raise
        self.started=time.monotonic()
        self.note.config(text='Recording locally. Stop to save. Speak naturally and leave a short pause at each end.')
        self.tick(self.capture)

    def tick(self,c):
        if self.capture is not c:return
        peak=c.peak
        c.peak=0
        db=20*math.log10(max(1,peak)/32768)
        self.meter['value']=max(0,60+db)
        self.clock.config(text=f'{c.frames/c.rate:.1f} s    {db:.0f} dBFS')
        try:
            active=c.stream.is_active()
        except Exception as exc:
            c.error=str(exc)
            active=False
        if c.error or c.frames>=LIMIT*c.rate or time.monotonic()-self.started>LIMIT+1 or not active:
            self.run(self.halt)
        else:self.w.after(100,lambda:self.tick(c))

    def halt(self):
        self.silence()
        if not self.capture:return
        c,self.capture=self.capture,None
        self.meter['value']=0
        self.clock.config(text='Up to 90 seconds')
        self.note.config(text='Recording stopped.')
        try:
            c.close()
        except Exception:
            self.tmp.unlink(missing_ok=True)
            raise
        try:
            self.add(self.tmp)
        except Exception as exc:
            raise RuntimeError(f'{exc}\nThe unsaved WAV is at {self.tmp}') from exc
        self.tmp.unlink(missing_ok=True)

        if self.auto.get() and self.cue.current()!=0:self.transcribe()

    def readiness(self):
        self.save()
        fav=[r for r in self.lib.rows if r['preferred']]
        missing=set(list(self.lines)[1:])-{r['cue'] for r in fav}
        room=[r for r in self.lib.rows if r['cue'].startswith('Room tone')]
        lines=[f'{len(fav)} of {len(self.lines)-1} favourites, {sum(r["seconds"] for r in fav):.1f} seconds including pauses',
               f'Latest room tone {room[-1]["rms"]} dBFS average' if room else 'No optional room tone.',
               'Listen to verify clarity and words. Levels cannot predict likeness.']
        for r in fav:
            issues=r['warnings']+([] if r['text'].strip() else ['Missing words'])
            if issues:lines.append(r['cue']+' - '+' '.join(issues))
        if missing:lines.extend(['Optional remaining cues',*sorted(missing)])
        messagebox.showinfo('Voice readiness','\n'.join(lines),parent=self.w)

    def levels(self):
        import tempfile
        self.save()
        r=self.current
        peak=r['peak']
        if peak>=-0.1 or peak < -30 or r['warnings']:
            messagebox.showinfo('Check levels','Review warnings and pauses. For clipping lower input gain and retry. For quiet speech check distance and input volume.',parent=self.w)
            return
        if -12<=peak<=-6:
            messagebox.showinfo('Check levels','Peak is within range. Listen for noise and distortion.',parent=self.w)
            return
        gain=-9-peak
        if not messagebox.askyesno('Check levels',f'Peak {peak} dBFS. Create a separate take with {gain:+.1f} dB gain for a peak near -9 dBFS? Noise changes too. Microphone settings stay unchanged.',parent=self.w):return
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'adjusted.wav'
            factor=10**(gain/20)
            with wave.open(str(self.lib.path(r)),'rb') as src,wave.open(str(path),'wb') as dst:
                dst.setparams(src.getparams())
                while raw:=src.readframes(8192):
                    samples=array.array('h',raw)
                    dst.writeframesraw(array.array('h',(max(-32768,min(32767,round(x*factor))) for x in samples)).tobytes())
            new=self.lib.add(path,r['cue'],r['text'],self.permission.get())
        self.refresh(new['id'])
        self.note.config(text='Adjusted copy selected. Compare before choosing a favourite.')

    def transcribe(self):
        import queue,threading
        if self.working or not self.permission.get() or not self.current:return
        self.save()
        self.silence()
        key=self.current['id']
        path=self.lib.path(self.current)
        result=queue.Queue()
        def work():
            try:
                from word_timing import recognize
                draft=' '.join(word for word,_ in recognize(path)).strip()
                if not draft:raise ValueError('No speech detected.')
                result.put((draft,None))
            except Exception as exc:result.put(('',str(exc)))
        def poll():
            try:draft,error=result.get_nowait()
            except queue.Empty:
                self.w.after(150,poll)
                return
            self.working=False
            self.state()
            self.note.config(text='Check the exact words against playback.')
            if error:
                messagebox.showerror('Local transcription','Enter words manually or check Faster Whisper and the cached small.en model in Narration > Voice setup.\n'+error,parent=self.w)
            elif self.current and self.current['id']==key and self.permission.get():
                if messagebox.askyesno('Review local draft',draft+'\n\nReplace and save the selected words? Choose No to keep them.',parent=self.w):
                    self.text.delete('1.0','end')
                    self.text.insert('1.0',draft)
                    self.run(self.save)
        self.working=True
        self.state()
        self.note.config(text='Transcribing locally. Wait for the draft before closing.')
        threading.Thread(target=work,daemon=True).start()
        self.w.after(150,poll)

    def add(self,path):
        row=self.lib.add(path,self.name,self.lines[self.name],self.permission.get())
        self.refresh(row['id'])
        self.note.config(text='Saved locally. Listen, check the words and choose a favourite or record another take.')

    def import_wav(self):
        p=filedialog.askopenfilename(parent=self.w,filetypes=[('PCM WAV','*.wav')])
        if p:self.add(p)

    def silence(self):
        if self.player:
            self.player.terminate()
            self.player.wait(timeout=3)
            self.player=None

    def play(self):
        self.silence()
        self.player=subprocess.Popen(['ffplay','-nodisp','-autoexit','-loglevel','error',str(self.lib.path(self.current))],
                                     creationflags=subprocess.CREATE_NO_WINDOW)
        self.w.after(200,self.poll)

    def poll(self):
        if self.player and self.player.poll() is None:self.w.after(200,self.poll)
        elif self.player:
            if self.player.returncode:self.note.config(text='Playback failed. Check your speakers and FFplay.')
            self.player=None
            self.state()

    def export(self):
        target=filedialog.asksaveasfilename(parent=self.w,defaultextension='.wav',filetypes=[('WAV','*.wav')])
        if target:
            if Path(target).resolve().is_relative_to(self.lib.root.resolve()):
                raise ValueError('Choose a folder outside the private library.')
            shutil.copyfile(self.lib.path(self.current),target)
            self.note.config(text='Copy saved. Close this window and use Import audio in Narration to place the recording.')

    def delete(self):
        if messagebox.askyesno('Delete this take?', 'Permanently remove this library recording and its words? Exported copies stay in place.',parent=self.w):
            self.silence()
            self.lib.delete(self.current)
            self.refresh()

    def close(self):
        if self.working:return
        if self.capture:
            self.note.config(text='Press Stop to finish the recording before closing.')
            return
        self.save()
        self.silence()
        if self.host:self.host.terminate()
        self.lock.close()
        self.w.destroy()
        if self.parent.winfo_exists():self.parent.grab_set()
