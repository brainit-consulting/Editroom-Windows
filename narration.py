"""Local narration clips, speech generation and sequence mixing."""
from storage import settings_root
import json,math,os,queue,subprocess as sp,sys,tempfile,threading,uuid
from pathlib import Path
import tkinter as tk
from tkinter import ttk,filedialog as fd,messagebox as mb

launch_lock=threading.Lock()
BASE=Path(__file__).resolve().parent
CONFIG=settings_root()/'speech.json'
PS=['powershell.exe','-NoProfile','-NonInteractive','-File',str(BASE/'windows_voice.ps1')]

def config():
    defaults=dict(whisper_python='',python='',packages='',folder=str(Path.home()/'Music'/'ReelChisel Narration'))
    if CONFIG.exists():defaults.update(json.loads(CONFIG.read_text(encoding='utf-8-sig')))
    return defaults

def execute(args,timeout=600):
    env=os.environ.copy()
    # A frozen editor must not redirect a separate Python interpreter to bundled modules.
    for key in ('PYTHONHOME','PYTHONPATH','_MEIPASS2'):env.pop(key,None)
    # PyInstaller sets a process DLL directory inherited by children. Restore
    # Windows defaults just for launch, then restore the editor's own directory.
    frozen=getattr(sys,'frozen',False)
    with launch_lock:
        if frozen:
            import ctypes
            ctypes.windll.kernel32.SetDllDirectoryW(None)
        try:
            child=sp.Popen(args,stdout=sp.PIPE,stderr=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW,env=env)
        finally:
            if frozen:ctypes.windll.kernel32.SetDllDirectoryW(str(BASE))
    try:
        stdout,stderr=child.communicate(timeout=timeout)
    except sp.TimeoutExpired:
        child.kill()
        child.communicate()
        raise
    result=sp.CompletedProcess(args,child.returncode,stdout,stderr)
    if result.returncode:raise ValueError(result.stderr.decode('utf-8','replace')[-800:] or 'Speech or media command failed')
    return result.stdout.decode('utf-8','replace')

def choices():
    cache=Path(os.environ.get('HF_HOME',Path.home()/'.cache'/'huggingface'))/'hub'/'models--hexgrad--Kokoro-82M'/'snapshots'
    local=sorted({p.stem for p in cache.glob('*/voices/*.pt') if p.stem.startswith(('af_','am_','bf_','bm_'))})
    voices=['Kokoro / '+v for v in local or ['af_heart']]
    try:windows=['Windows / '+v for v in execute(PS,15).splitlines() if v.strip()]
    except (OSError,ValueError,sp.TimeoutExpired):windows=[]
    return voices+windows

def duration(path):
    info=json.loads(execute(['ffprobe','-v','error','-select_streams','a:0','-show_streams','-show_format','-of','json',str(path)]))
    if not info['streams']:raise ValueError('Select a file containing sound.')
    length=float(info['streams'][0].get('duration') or info['format']['duration'])
    if not math.isfinite(length) or length<=0:raise ValueError('Invalid audio duration')
    return length

def generate(text,voice,speed,settings=None):
    cfg=settings or config()
    if not text.strip() or len(text)>5000:raise ValueError('Enter 1 to 5,000 characters.')
    if not .5<=speed<=2:raise ValueError('Use a speed between 0.5 and 2.')
    folder=Path(cfg['folder']).expanduser().resolve()
    folder.mkdir(parents=True,exist_ok=True)
    output=folder/('Narration-'+uuid.uuid4().hex[:12]+'.wav')
    engine,name=voice.split(' / ',1)
    if engine=='Kokoro':
        if not Path(cfg['python']).is_file():raise ValueError('Choose your Kokoro Python executable under Voice setup, or select a Windows voice.')
        args=[cfg['python'],'-I',str(BASE/'kokoro_worker.py')]
    elif engine=='Windows':args=PS
    else:raise ValueError('Choose an installed voice')
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        wav=Path(temp)/'speech.wav'
        job=Path(temp)/'job.json'
        job.write_text(json.dumps(dict(text=text,voice=name,speed=speed,output=str(wav),packages=cfg.get('packages',''))),encoding='utf-8')
        execute(args+[str(job)])
        length=duration(wav)
        side=wav.with_suffix('.words.json')
        words=json.loads(side.read_text(encoding='utf8')) if side.exists() else []
        wav.rename(output)
    return dict(path=str(output),duration=length,text=text,voice=voice,speed=speed,words=words)

def validate(item):
    for key,low,high in [('at',0,86400),('gain',0,4),('bed',0,1),('duration',.001,86400)]:
        if not low<=item[key]<=high:raise ValueError(f'Use {low} to {high} for {key}.')

def mix(voices,picture=0,layers=(),size="1920:1080",quality=18,folder=None,fps="30"):
    import tracks
    if not voices and not layers:return []
    args=[]
    filters=[]
    solo=any(c.get('solo') for c in layers)
    factors=['1']
    labels=['[bed]']
    for i,c in enumerate(voices,1):
        validate(c)
        args+=['-i',c['path']]
        start=c['at']
        end=start+c['duration']
        gain=0 if solo else c['gain']
        if gain>0 and c['bed']<1:
            # Ease down just before speech and recover gently after the take.
            factors.append(f"1-(1-{c['bed']})*clip(min((t-{start}+.10)/.10,({end}+.18-t)/.18),0,1)")
        filters.append(f"[{i+picture}:a:0]aresample=48000,asetpts=PTS-STARTPTS,volume={gain},adelay={round(start*48000)}S:all=1[v{i}]")
        labels.append(f'[v{i}]')
    duck=factors[0]
    for factor in factors[1:]:duck=f'min({duck},{factor})'
    heard=[c for c in layers if tracks.audible(c,solo)]
    sounds=[c for c in heard if c['kind'] in tracks.SOUNDS]
    sounds.extend(dict(c,fade_in=0,fade_out=0,duck=True) for c in heard if c['kind']=='B-roll' and c['gain'])
    for j,c in enumerate(sounds):
        args+=['-i',c['path']]
        idx=picture+len(voices)+1+j
        chain=f"[{idx}:a:0]atrim=start={c['trim']}:duration={c['duration']},asetpts=PTS-STARTPTS,aresample=48000,volume={c['gain']}"
        if c['fade_in']:chain+=f",afade=t=in:d={c['fade_in']}"
        if c['fade_out']:chain+=f",afade=t=out:st={c['duration']-c['fade_out']}:d={c['fade_out']}"
        chain+=f",adelay={round(c['at']*48000)}S:all=1"
        if c['duck']:chain+=f",volume='{duck}':eval=frame"
        filters.append(chain+f'[sound{j}]')
        labels.append(f'[sound{j}]')
    bed='0' if solo else duck
    filters.append(f"[0:a]volume='{bed}':eval=frame[bed]")
    filters.append(''.join(labels)+f'amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.95:level=0:latency=1[mix]')
    overlays=tracks.visuals(layers)
    extra,graph,video=tracks.composite(f'[{picture}:v]',overlays,size,picture+len(voices)+len(sounds)+1,fps=fps)
    import tutorial, titles, captions
    has_titles=any(v['kind'] in (titles.KIND,captions.KIND) for v in layers)
    more,video=titles.graph(video,layers,folder)
    graph.extend(more)
    more,video=captions.graph(video,layers,folder)
    graph.extend(more)
    cues=[v for v in layers if v['kind']==tutorial.KIND]
    more,video=tutorial.graph(video,cues,folder,fps)
    graph.extend(more)
    codec=['libx264','-preset','veryfast','-crf',str(quality),'-pix_fmt','yuv420p'] if overlays or cues or has_titles else ['copy']
    spec=';'.join(filters+graph)
    options=['-filter_complex',spec]
    if cues and len(spec)>8000:
        script=Path(folder)/'mix.ffgraph'
        script.write_text(spec,encoding='utf8')
        options=['-filter_complex_script',str(script)]
    return args+extra+options+['-map',video if overlays or cues or has_titles else f'{picture}:v:0','-map','[mix]','-ac','2','-c:v',*codec]


def load(items,folder):
    result=[]
    replacements={}
    for raw in items:
        item=raw.copy()
        old=item['path']
        if old not in replacements:
            p=folder/old
            if not p.is_file():
                chosen=fd.askopenfilename(title='Locate narration '+p.name,initialdir=str(folder))
                if not chosen:return None
                p=Path(chosen)
            replacements[old]=str(p.resolve()),duration(p)
        item['path'],item['duration']=replacements[old]
        validate(item)
        result.append(item)
    return result

class Studio:
    def __init__(self,root,rows,voices,refresh,position,help_text):
        self.root,self.rows,self.voices=root,rows,voices
        self.refresh,self.position,self.help_text=refresh,position,help_text
        self.draft=''
        self.take=None
        self.busy=False
        self.window=None
        self.initial=None
        self.available=None
        self.player=None

    def setup(self):
        cfg=config()
        w=tk.Toplevel(self.window)
        w.title('Local voice setup')
        w.transient(self.window)
        w.grab_set()
        fields={}
        for key,title in [('folder','Folder for generated WAV files'),('python','Optional Kokoro Python executable'),('packages','Optional alternate site-packages folder'),('whisper_python','Optional Faster Whisper Python (blank uses system Python)')]:
            ttk.Label(w,text=title).pack(anchor='w',padx=12,pady=4)
            bar=ttk.Frame(w)
            bar.pack(fill='x',padx=12)
            value=tk.StringVar(value=cfg[key])
            fields[key]=value
            ttk.Entry(bar,textvariable=value,width=60).pack(side='left',fill='x',expand=True)
            def browse(k=key,v=value):
                choice=(fd.askopenfilename if k in ('python','whisper_python') else fd.askdirectory)(parent=w)
                if choice:v.set(choice)
            ttk.Button(bar,text='Browse',command=browse).pack(side='right')
        def save():
            settings={k:v.get().strip() for k,v in fields.items()}
            if not settings['folder']:raise ValueError('Choose a narration folder')
            CONFIG.parent.mkdir(parents=True,exist_ok=True)
            CONFIG.write_text(json.dumps(settings,indent=2),encoding='utf-8')
            self.available=choices()
            self.combo.configure(values=self.available)
            self.voice.set(self.available[0])
            w.destroy()
        ttk.Button(w,text='Save voice setup',command=save).pack(pady=12)
        w.bind('<Destroy>',lambda e:self.window.grab_set() if e.widget is w and self.window.winfo_exists() else None)

    def stop(self):
        if self.player and self.player.poll() is None:self.player.terminate()
        self.player=None

    def open(self,proposal=None):
        if self.window and self.window.winfo_exists():
            self.window.lift()
            return
        w=self.window=tk.Toplevel(self.root)
        w.title('Narration Studio')
        w.transient(self.root)
        w.grab_set()
        w.configure(bg='#152633')
        w.columnconfigure(0,weight=1)
        w.rowconfigure(2,weight=1)
        w.rowconfigure(6,weight=1)
        self.available=self.available or choices()
        self.voice=tk.StringVar(value=self.initial[0] if self.initial else self.available[0])
        self.speed=tk.StringVar(value=self.initial[1] if self.initial else '1')
        self.at=tk.StringVar(value=f'{self.position():.3f}')
        self.gain=tk.StringVar(value='1')
        self.bed=tk.StringVar(value='0.25')
        hint='Generate a take or import a recording. Listen, then add it to the track.'
        if not Path(config()['python']).is_file():
            hint='For Kokoro, choose Voice setup. You can also select a Windows voice or import audio.'
        self.note=tk.StringVar(value=hint)
        def bar(n):
            f=tk.Frame(w,bg='#152633')
            f.grid(row=n,column=0,sticky='ew',padx=14,pady=5)
            return f
        def label(f,text):tk.Label(f,text=text,bg='#152633',fg='#e8f6f4').pack(side='left',padx=4)
        def button(f,text,fn):ttk.Button(f,text=text,command=fn).pack(side='left',padx=3)
        def field(f,title,var):
            label(f,title)
            ttk.Entry(f,textvariable=var,width=7).pack(side='left')
        header=bar(0)
        label(header,'NARRATION STUDIO')
        button(header,'Voice setup',self.setup)
        def personal():
            import personal_voice
            try:
                self.stop()
                personal_voice.Studio(w)
            except Exception as exc:
                mb.showerror('Personal Voice Studio',str(exc),parent=w)
        button(header,'My Voice',personal)
        def explain(*_):mb.showinfo('Narration Studio',self.help_text,parent=w)
        button(header,'Help (F1)',explain)
        w.bind('<F1>',explain)
        controls=bar(1)
        label(controls,'Voice')
        self.combo=ttk.Combobox(controls,textvariable=self.voice,values=self.available,state='readonly',width=31)
        self.combo.pack(side='left')
        field(controls,'Speed',self.speed)
        button(controls,'Generate',self.generate)
        button(controls,'Import audio',self.import_audio)
        button(controls,'Generate and add',lambda:self.generate(True))
        self.script=tk.Text(w,width=64,height=5,wrap='word',padx=10,pady=8,undo=True)
        self.script.grid(row=2,column=0,sticky='nsew',padx=16)
        self.script.insert('1.0',self.draft)
        preview=bar(3)
        button(preview,'Listen',self.listen)
        button(preview,'Stop',self.stop)
        self.take_label=tk.StringVar()
        tk.Label(preview,textvariable=self.take_label,bg='#152633',fg='#98e4d3').pack(side='left')
        placement=bar(4)
        field(placement,'Start (s)',self.at)
        field(placement,'Voice level',self.gain)
        field(placement,'Original level during speech',self.bed)
        anchorbar=bar(5)
        self.links=['Fixed sequence time']+[f"Follow clip {i+1} · {Path(c['path']).name}" for i,c in enumerate(self.rows)]
        self.link=tk.StringVar(value=self.links[0])
        label(anchorbar,'Timing')
        ttk.Combobox(anchorbar,values=self.links,textvariable=self.link,state='readonly',width=38).pack(side='left')
        label(anchorbar,'Start (s) always uses movie time.')
        actions=bar(8)
        button(actions,'Add to track',lambda:self.place(False))
        button(actions,'Update selected',lambda:self.place(True))
        button(actions,'Remove selected',self.remove)
        button(actions,'Mix all',self.mix_all)
        button(actions,'Done',self.close)
        self.list=tk.Listbox(w,height=4,exportselection=False,bg='#263d50',fg='white',selectbackground='#126f78')
        self.list.grid(row=6,column=0,sticky='nsew',padx=16)
        self.list.bind('<<ListboxSelect>>',self.select)
        tk.Label(w,textvariable=self.note,wraplength=620,bg='#152633',fg='#ffcf79').grid(row=7,column=0,pady=10)
        w.protocol('WM_DELETE_WINDOW',self.close)
        self.redraw()
        if proposal:
            self.take=None
            self.script.delete('1.0','end')
            self.script.insert('1.0',proposal['text'])
            self.at.set(str(proposal['at']))
            self.speed.set(str(proposal['speed']))
            if proposal.get('voice') in self.available:self.voice.set(proposal['voice'])
            self.note.set('Agent draft. Check the script, voice and timing. Choose Generate, Listen, then Add to track.')
            self.redraw()

    def close(self):
        if self.busy:
            self.note.set('Wait for speech generation to finish.')
            return
        self.stop()
        self.initial=(self.voice.get(),self.speed.get())
        self.draft=self.script.get('1.0','end-1c')
        self.window.destroy()

    def redraw(self):
        self.list.delete(0,'end')
        for c in self.voices:
            binding=next((f'Clip {i+1}' for i,r in enumerate(self.rows) if r.get('id')==c.get('anchor') and c.get('anchor')),'Missing clip' if c.get('anchor') else 'Fixed')
            self.list.insert('end',f"  {binding}    {c['at']:.2f} – {c['at']+c['duration']:.2f} s     {c.get('voice','Recording')}     {c.get('text','')[:40] or Path(c['path']).name}")
        self.take_label.set('No take selected' if not self.take else f"  {Path(self.take['path']).name}   /   {self.take['duration']:.2f} s")

    def select(self,_):
        if self.busy or not self.list.curselection():return
        self.take=self.voices[self.list.curselection()[0]].copy()
        self.link.set(next((self.links[i+1] for i,c in enumerate(self.rows) if c.get('id')==self.take.get('anchor') and c.get('id')),self.links[0]))
        for name in ('at','gain','bed'):getattr(self,name).set(str(self.take[name]))
        self.script.delete('1.0','end')
        self.script.insert('1.0',self.take.get('text',''))
        if self.take.get('voice') in self.available:self.voice.set(self.take['voice'])
        self.speed.set(str(self.take.get('speed',1)))
        self.take_label.set(f"  {Path(self.take['path']).name}   /   {self.take['duration']:.2f} s")

    def generate(self,place_after=False):
        if self.busy:return
        args=(self.script.get('1.0','end-1c').strip(),self.voice.get(),float(self.speed.get()))
        self.busy=True
        self.take=None
        self.take_label.set('Generating locally…')
        self.note.set('The first Kokoro render can take several minutes. Keep Studio open.')
        result=queue.Queue()
        def worker():
            try:result.put(generate(*args))
            except Exception as exc:result.put(exc)
        def poll():
            if result.empty():
                self.window.after(150,poll)
                return
            self.busy=False
            value=result.get()
            if isinstance(value,Exception):
                self.take_label.set('Generation failed')
                self.note.set(str(value))
                return
            self.take=value
            self.take_label.set(f"  {Path(value['path']).name}   /   {value['duration']:.2f} s")
            self.note.set('Take ready. Listen, then Add to track or Update selected.')
            if place_after:self.place(False)
        threading.Thread(target=worker,daemon=True).start()
        poll()

    def import_audio(self):
        if self.busy:return
        path=fd.askopenfilename(parent=self.window,title='Select a recording')
        if path:
            self.take=dict(path=path,duration=duration(path))
            self.take_label.set(f"  {Path(path).name}   /   {self.take['duration']:.2f} s")
            self.script.delete('1.0','end')
            self.note.set('Recording ready. Choose Add to track or Update selected.')

    def listen(self):
        if not self.take:raise ValueError('Generate or select a take first')
        self.stop()
        self.player=sp.Popen(['ffplay','-nodisp','-autoexit',self.take['path']],creationflags=sp.CREATE_NO_WINDOW)

    def selected(self):
        if not self.list.curselection():raise ValueError('Select a narration row first')
        return self.list.curselection()[0]

    def place(self,replace):
        if not self.take:raise ValueError('Generate or import audio first')
        if 'text' in self.take and (self.script.get('1.0','end-1c').strip()!=self.take['text'] or float(self.speed.get())!=self.take.get('speed',1) or (self.take.get('voice') in self.available and self.voice.get()!=self.take['voice'])):
            raise ValueError('The script, voice or speed changed. Generate a fresh take before placing it.')
        c=dict(self.take,at=float(self.at.get()),gain=float(self.gain.get()),bed=float(self.bed.get()))
        validate(c)
        c.pop('anchor',None)
        c.pop('offset',None)
        linked=self.links.index(self.link.get())-1
        if linked>=0:
            clip=self.rows[linked]
            offset=c['at']-sum(r['end']-r['start'] for r in self.rows[:linked])
            if offset<0 or offset+c['duration']>clip['end']-clip['start']+.001:
                raise ValueError('Choose a movie start and duration inside that clip, or use fixed sequence time.')
            c.update(anchor=clip['id'],offset=offset)
        length=sum(row['end']-row['start'] for row in self.rows)
        if c['at']>=length:raise ValueError('Choose a start inside the video sequence')
        if c['at']+c['duration']>length and not mb.askyesno('Narration extends past the video','Playback and export will stop at the video end. Keep this placement?',parent=self.window):return
        if replace:
            c['take_id']=self.voices[self.selected()].get('take_id') or uuid.uuid4().hex
            self.voices[self.selected()]=c
        else:self.voices.append(c)
        self.refresh(c['at'])
        self.redraw()
        self.note.set('Track updated. Choose Done and Play sequence to hear the mix. Save as to keep the project.')

    def mix_all(self):
        if not self.voices:return
        gain,bed=float(self.gain.get()),float(self.bed.get())
        if not 0<=gain<=4 or not 0<=bed<=1:raise ValueError('Voice level must be 0–4 and original level 0–1.')
        if not mb.askyesno('Apply mix to all takes?',f'Replace levels on {len(self.voices)} takes with voice {gain:g} and original {bed:g}? Timing and recordings stay unchanged.',parent=self.window):return
        for item in self.voices:item.update(gain=gain,bed=bed)
        self.refresh()
        self.redraw()
        self.note.set('Mix applied to all takes. Close Studio and use Undo to restore previous levels.')

    def remove(self):
        self.voices.pop(self.selected())
        self.refresh()
        self.redraw()
        self.note.set('Removed from timeline. The audio file is unchanged.')
