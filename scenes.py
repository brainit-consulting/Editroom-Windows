"""Clip-relative narration and a reviewable, measured speech pass."""
import math,queue,threading,uuid
import tkinter as tk
from tkinter import ttk,messagebox as mb
import narration
from pathlib import Path

def identify(rows):
    seen=set()
    for c in rows:
        if not c.get('id') or c['id'] in seen:c['id']=uuid.uuid4().hex
        seen.add(c['id'])

def layout(rows):
    start=0.
    for i,c in enumerate(rows):
        length=c['end']-c['start']
        yield i,c,start,length
        start+=length

def split(c,at,voices):
    left,right=dict(c,end=at),dict(c,start=at,id=uuid.uuid4().hex)
    left.pop('transition',None)
    import motion_keys
    cut=at-c['start']
    motion_keys.split(c,left,right,cut/(c['end']-c['start']))
    for v in voices:
        if v.get('anchor') and v['anchor']==c.get('id') and v['offset']>=cut:
            v.update(anchor=right['id'],offset=v['offset']-cut)
    return left,right

def sync(rows,voices):
    positions={c.get('id'):(i,start,length) for i,c,start,length in layout(rows)}
    issues=[]
    for n,v in enumerate(voices,1):
        if not v.get('anchor'):continue
        if v['anchor'] not in positions:
            issues.append(f'Voice {n} lost its clip. Reattach it, switch to fixed timing or remove it.')
            continue
        i,start,length=positions[v['anchor']]
        offset=v['offset']
        if not math.isfinite(offset) or offset<0:raise ValueError('Invalid clip offset')
        v['at']=start+offset
        if offset+v['duration']>length+.001:
            issues.append(f'Voice {n} runs past clip {i+1}. Shorten it or switch to fixed timing.')
    return issues

def plan(rows,voices,lines,voice,speed,bed,cache,generate=narration.generate):
    added=[]
    errors=[]
    for i,c,start,length in layout(rows):
        line=lines.get(i)
        if not line:continue
        text,offset=line
        available=length-offset-.12
        if not math.isfinite(offset) or offset<0 or available<=0:
            errors.append(f'Clip {i+1} needs an earlier start.')
            continue
        if any(v['at']<start+length and v['at']+v['duration']>start+offset for v in voices):
            errors.append(f'Clip {i+1} already has narration in this interval. Clear this line or move the existing take.')
            continue
        rate=speed
        for attempt in range(3):
            key=(text,voice,rate)
            if key not in cache:cache[key]=generate(text,voice,rate)
            take=cache[key]
            if take['duration']<=available:break
            faster=min(2,speed*1.12,rate*take['duration']/available*1.025)
            if faster<=rate+.001:break
            rate=faster
        if take['duration']>available:
            errors.append(f"Clip {i+1} needs {take['duration']:.1f}s but has {available:.1f}s. Shorten its line.")
            continue
        item=dict(take,anchor=c['id'],offset=offset,at=start+offset,gain=1.,bed=bed)
        narration.validate(item)
        added.append(item)
    if errors:raise ValueError('\n'.join(errors))
    if not added:raise ValueError('Enter at least one line of narration.')
    return added

def dialog(root,rows,voices,refresh,help_text,proposal=None):
    if not rows:raise ValueError('Import footage before writing a scene script.')
    w=tk.Toplevel(root)
    w.title('Scene scripts')
    w.transient(root)
    w.grab_set()
    w.geometry('850x600')
    ttk.Label(w,text='Write one line per clip',font=('Segoe UI',17,'bold')).pack(anchor='w',padx=16,pady=8)
    ttk.Label(w,text='Leave a line blank for silence or to keep existing speech. Start is measured from each clip opening.').pack(anchor='w',padx=16)
    controls=ttk.Frame(w)
    controls.pack(fill='x',padx=14,pady=10)
    options=narration.choices()
    voice=tk.StringVar(value=options[0])
    speed=tk.StringVar(value='1')
    bed=tk.StringVar(value='0.25')
    ttk.Combobox(controls,values=options,textvariable=voice,state='readonly',width=32).pack(side='left')
    for label,var in [('Speed',speed),('Original level',bed)]:
        ttk.Label(controls,text=label).pack(side='left',padx=6)
        ttk.Entry(controls,width=6,textvariable=var).pack(side='left')
    note=tk.StringVar(value='Speech is measured locally. Fitting can increase speed by up to 12%. Long lines are flagged.')
    ttk.Label(w,textvariable=note,wraplength=790).pack(side='bottom',pady=8)
    actions=ttk.Frame(w)
    actions.pack(side='bottom',pady=5)
    canvas=tk.Canvas(w,highlightthickness=0)
    scroll=ttk.Scrollbar(w,command=canvas.yview)
    scroll.pack(side='right',fill='y')
    canvas.configure(yscrollcommand=scroll.set)
    canvas.pack(fill='both',expand=True)
    body=ttk.Frame(canvas)
    window=canvas.create_window(0,0,anchor='nw',window=body)
    body.bind('<Configure>',lambda _:canvas.configure(scrollregion=canvas.bbox('all')))
    canvas.bind('<Configure>',lambda e:canvas.itemconfigure(window,width=e.width))
    fields={}
    initial={p['clip']-1:p for p in proposal or []}
    for i,c,start,length in layout(rows):
        line=ttk.Frame(body)
        line.pack(fill='x',padx=15,pady=7)
        ttk.Label(line,text=f"{i+1:02}    {start:.2f}–{start+length:.2f} s    {Path(c['path']).name}    ·    about {max(0,int((length-.35)*2.3))} words").pack(anchor='w')
        offset=tk.StringVar(value=str(initial.get(i,{}).get('offset',.15)))
        ttk.Label(line,text='Start (s)').pack(side='left')
        entry=ttk.Entry(line,textvariable=offset,width=7)
        entry.pack(side='left',padx=6)
        script=tk.Text(line,height=2,wrap='word',undo=True)
        script.insert('1.0',initial.get(i,{}).get('text',''))
        script.pack(fill='x',expand=True)
        fields[i]=(script,offset,entry)
    busy=False
    cache={}
    def close():
        if not busy:w.destroy()
    w.protocol('WM_DELETE_WINDOW',close)
    def explain(*_):mb.showinfo('Scene scripts',help_text,parent=w)
    w.bind('<F1>',explain)
    def build():
        nonlocal busy
        if busy:return
        lines={i:(s.get('1.0','end-1c').strip(),float(o.get())) for i,(s,o,_) in fields.items() if s.get('1.0','end-1c').strip()}
        args=(rows,voices,lines,voice.get(),float(speed.get()),float(bed.get()),cache)
        if not .5<=args[4]<=2 or not 0<=args[5]<=1:raise ValueError('Check speed (0.5–2) and original level (0–1).')
        busy=True
        controls_to_lock=[x for x in controls.winfo_children() if x.winfo_class()!='TLabel']+[x for s,_,e in fields.values() for x in (s,e)]
        states=[x.cget('state') for x in controls_to_lock]
        for x in controls_to_lock:x.configure(state='disabled')
        note.set('Generating and measuring speech locally. Keep this window open.')
        results=queue.Queue()
        def work():
            try:results.put(plan(*args))
            except Exception as exc:results.put(exc)
        def poll():
            nonlocal busy
            if results.empty():w.after(180,poll);return
            result=results.get()
            busy=False
            for x,state in zip(controls_to_lock,states):x.configure(state=state)
            if isinstance(result,Exception):
                note.set('No timeline changes. Revise and retry. Unchanged takes are reused.')
                mb.showwarning('Review timing',str(result),parent=w)
                return
            voices.extend(result)
            w.destroy()
            refresh(result[0]['at'])
        threading.Thread(target=work,daemon=True).start()
        poll()
    def copy_prompt():
        w.clipboard_clear()
        w.clipboard_append("Use ReelChisel to inspect my timeline. Ask me to share representative frames near the beginning, middle and end of relevant clips. Match short, natural narration to visible actions. Leave existing narration and intentional pauses alone. Use propose_scene_scripts with clip-relative offsets, allowing about two words per available second. Tell me where you are uncertain.")
        note.set('Prompt copied. Close this window, then paste it into your connected agent.')
    for label,fn in [('Generate and fit',build),('Copy agent prompt',copy_prompt),('Help (F1)',explain),('Cancel',close)]:
        ttk.Button(actions,text=label,command=fn).pack(side='left',padx=5)
