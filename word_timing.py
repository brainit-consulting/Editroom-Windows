"""Match spoken phrases locally. All stored times are seconds from the take start."""
import math,re,unicodedata,uuid

def terms(text):
    return re.findall(r"[^\W_]+",unicodedata.normalize('NFKC',text).casefold().replace("’","").replace("'",""))

def identify(voices):
    seen=set()
    for v in voices:
        if not v.get('take_id') or v['take_id'] in seen:v['take_id']=uuid.uuid4().hex
        seen.add(v['take_id'])

def matches(v,phrase):
    wanted=terms(phrase)
    if not wanted:raise ValueError('Enter a spoken word or phrase.')
    words=[(word,float(t)) for text,t in v.get('words',[]) for word in terms(text)]
    if not words:raise ValueError('No word times. In Tutorial choose Word timing and analyse this take, or generate it with Kokoro.')
    labels=[w for w,t in words]
    hits=[t for i,(_,t) in enumerate(words) if labels[i:i+len(wanted)]==wanted]
    if not hits:raise ValueError('No matching phrase. Check the wording in Word timing.')
    return hits

def link(v,phrase,occurrence=None,nudge=0):
    hits=matches(v,phrase)
    if occurrence is None and len(hits)>1:raise ValueError(f'Found {len(hits)} matches. Choose an occurrence starting at 1.')
    n=1 if occurrence is None else occurrence
    if type(n)!=int or not 1<=n<=len(hits):raise ValueError(f'Choose occurrence 1 to {len(hits)}.')
    if not math.isfinite(float(nudge)):raise ValueError('Use a finite adjustment in seconds.')
    return dict(take=v['take_id'],phrase=phrase,occurrence=n,nudge=float(nudge))

def align(c,v,binding,fit=False):
    b=link(v,binding['phrase'],binding['occurrence'],binding['nudge'])
    when=v['at']+matches(v,b['phrase'])[b['occurrence']-1]+b['nudge']
    if not math.isfinite(when) or when<0:raise ValueError('The adjusted click precedes the movie.')
    delay=c['click_at']
    if fit:delay=min(delay,when)
    if when<delay:raise ValueError('Shorten Click after start or adjust the word timing.')
    c.update(at=round(when-delay,6),click_at=delay,travel=min(c['travel'],delay),binding=b)

def sync(layers,voices):
    by_id={v['take_id']:v for v in voices if v.get('take_id')}
    errors=[]
    for i,c in enumerate(layers,1):
        b=c.get('binding')
        if not b:continue
        try:
            if b['take'] not in by_id:raise ValueError('Narration was removed.')
            align(c,by_id[b['take']],b)
        except (KeyError,TypeError,ValueError) as exc:
            errors.append(f'Tutorial layer {i}: {exc} Reconnect in Word timing or choose Manual timing.')
    return errors

def recognize(path):
    import json,shutil,tempfile,narration
    from pathlib import Path
    python=narration.config().get('whisper_python') or shutil.which('python')
    if not python:raise ValueError('Select a Faster Whisper Python executable in Narration → Voice setup.')
    with tempfile.TemporaryDirectory() as tmp:
        result=Path(tmp)/'words.json'
        narration.execute([python,str(narration.BASE/'word_worker.py'),str(Path(path).resolve()),str(result)],timeout=1800)
        return json.loads(result.read_text(encoding='utf8'))

def picker(parent,v,initial,apply):
    import tkinter as tk
    from tkinter import ttk
    import queue,threading
    w=tk.Toplevel(parent);w.title('Word timing');w.transient(parent);w.grab_set()
    f=ttk.Frame(w,padding=14);f.pack(fill='both',expand=True)
    old=initial if initial and initial['take']==v['take_id'] else {}
    phrase=tk.StringVar(value=old.get('phrase',''))
    occurrence=tk.StringVar(value=str(old.get('occurrence',1)))
    nudge=tk.StringVar(value=str(old.get('nudge',0)))
    follow=tk.BooleanVar(value=True);note=tk.StringVar()
    ttk.Label(f,text='Choose the word where the click should land',font=('Segoe UI',12,'bold')).pack(anchor='w')
    ttk.Label(f,text='Times are measured from the start of this narration take.').pack(anchor='w')
    row=ttk.Frame(f);row.pack(fill='both',expand=True,pady=6)
    box=tk.Listbox(row,height=9,width=55,exportselection=False)
    scroll=ttk.Scrollbar(row,command=box.yview);scroll.pack(side='right',fill='y')
    box.configure(yscrollcommand=scroll.set);box.pack(fill='both',expand=True)
    displayed=[]
    def populate():
        box.delete(0,'end')
        displayed[:]=[(text,t) for text,t in v.get('words',[]) if terms(text)]
        for text,t in displayed:box.insert('end',f'{t:8.3f} s     {text}')
        note.set('Select a word or type a phrase below.' if box.size() else 'No timestamps yet. Analyse this take locally or use manual timing.')
    def select(_):
        if not box.curselection():return
        text,t=displayed[box.curselection()[0]]
        if not terms(text):return
        phrase.set(text);occurrence.set(str(matches(v,text).index(t)+1))
    box.bind('<<ListboxSelect>>',select)
    def analyse():
        jobs=queue.Queue();analyse_button.configure(state='disabled')
        note.set('Listening locally with Faster Whisper. Long recordings can take several minutes.')
        def worker():
            try:jobs.put(recognize(v['path']))
            except Exception as exc:jobs.put(exc)
        def poll():
            if jobs.empty():w.after(150,poll);return
            result=jobs.get();analyse_button.configure(state='normal')
            if isinstance(result,Exception):
                note.set('Check Faster Whisper and the cached small.en model in Voice setup. '+str(result)[-220:]);return
            v['words']=result;populate();update()
        threading.Thread(target=worker,daemon=True).start();w.after(150,poll)
    analyse_button=ttk.Button(f,text='Analyse audio locally',command=analyse)
    analyse_button.pack(anchor='w')
    for label,var in [('Word or phrase',phrase),('Occurrence (1 = first)',occurrence),('Adjust seconds (− earlier, + later)',nudge)]:
        row=ttk.Frame(f);row.pack(fill='x',pady=3)
        ttk.Label(row,text=label,width=32).pack(side='left')
        ttk.Entry(row,textvariable=var,width=25).pack(side='left',fill='x',expand=True)
    adjustment=ttk.Frame(f);adjustment.pack(fill='x')
    def move(delta):
        try:nudge.set(str(round(float(nudge.get())+delta,4)))
        except ValueError:note.set('Enter a number of seconds first.')
    ttk.Button(adjustment,text='50 ms earlier',command=lambda:move(-.05)).pack(side='left')
    ttk.Button(adjustment,text='Reset',command=lambda:nudge.set('0')).pack(side='left')
    ttk.Button(adjustment,text='50 ms later',command=lambda:move(.05)).pack(side='left')
    landing=tk.StringVar()
    def update(*_):
        try:
            hits=matches(v,phrase.get());n=int(occurrence.get())
            if not 1<=n<=len(hits):raise ValueError()
            landing.set(f'Match {n} of {len(hits)}   ·   Movie click at {v["at"]+hits[n-1]+float(nudge.get()):.3f} s')
        except (ValueError,IndexError):landing.set('Choose a matching word and occurrence.')
    for var in (phrase,occurrence,nudge):var.trace_add('write',update)
    ttk.Label(f,textvariable=landing).pack(anchor='w',pady=4);update()
    ttk.Checkbutton(f,text='Follow this word when the narration moves or is replaced',variable=follow).pack(anchor='w')
    ttk.Label(f,textvariable=note,wraplength=420).pack(anchor='w',pady=7)
    def close():
        w.destroy();parent.grab_set()
    def use():
        try:apply(link(v,phrase.get(),int(occurrence.get()),float(nudge.get())),follow.get())
        except (ValueError,TypeError) as exc:note.set(str(exc));return
        close()
    ttk.Button(f,text='Align to word',command=use).pack(side='right')
    ttk.Button(f,text='Cancel',command=close).pack(side='right')
    w.protocol('WM_DELETE_WINDOW',close);w.bind('<Escape>',lambda _:close());populate()
