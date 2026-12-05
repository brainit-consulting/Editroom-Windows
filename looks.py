"""Non-destructive cinematic looks for picture clips and B-roll."""
import json
from pathlib import Path

RANGES={'temperature':(-100,100,0),'contrast':(25,200,100),'saturation':(0,200,100),
        'vignette':(0,100,0),'grain':(0,100,0),'shake':(0,100,0),'speed':(1,10,4)}
ASPECTS=('Original','2.39:1','2.00:1','1.85:1','4:3','1:1')
PRESETS={
    'Original':{},
    'Golden hour':dict(temperature=35,contrast=108,saturation=112,vignette=32),
    'Cool night':dict(temperature=-42,contrast=118,saturation=76,vignette=48),
    'Vintage print':dict(temperature=24,contrast=88,saturation=68,grain=36,vignette=38,aspect='4:3'),
    'Film noir':dict(contrast=138,saturation=0,grain=28,vignette=60,aspect='1.85:1'),
    'Wide cinema':dict(contrast=112,saturation=90,vignette=24,aspect='2.39:1'),
    'Handheld':dict(shake=24,speed=3),
    'Action':dict(contrast=120,saturation=85,shake=48,speed=6,aspect='2.39:1')}
def validate(raw):
    if not isinstance(raw,dict) or set(raw)-set(RANGES)-{'aspect'}:raise ValueError('Unknown look settings.')
    out={}
    for key,(low,high,default) in RANGES.items():
        value=raw.get(key,default)
        if type(value) not in (int,float) or not low<=value<=high or int(value)!=value:
            raise ValueError(f'{key.title()} must be a whole number from {low} to {high}.')
        if value!=default:out[key]=int(value)
    aspect=raw.get('aspect','Original')
    if aspect not in ASPECTS:raise ValueError('Choose a supported frame shape.')
    if aspect!='Original':out['aspect']=aspect
    return out

def apply(c,raw):
    result=c.copy()
    look=validate(raw)
    if look:result['look']=look
    else:result.pop('look',None)
    return result

def filters(c,fps,instant=None):
    v=validate(c.get('look',{}))
    parts=[]
    if v.get('shake'):
        # Sample inside the image to avoid exposed edges. Reserve up to 6% on each side.
        margin=v['shake']*.0006
        t=f'(on/({fps}))' if instant is None else str(float(instant))
        phase=f'({t}*{v.get("speed",4)}*2*PI)'
        x=f'{margin}*(1+.6*sin({phase})+.4*sin(1.73*{phase}))'
        y=f'{margin}*(1+.55*cos(.81*{phase})+.45*sin(1.31*{phase}))'
        points=[]
        for u,b in ((0,0),(1,0),(0,1),(1,1)):
            points.extend([f"'W*({x}+{u*(1-2*margin)})'",f"'H*({y}+{b*(1-2*margin)})'"])
        parts.append('perspective='+':'.join(points)+':eval=frame')
    if v.get('temperature'):
        k=v['temperature']*.002
        parts.append(f'colorbalance=rm={k}:bm={-k}:rh={k*.5}:bh={-k*.5}:pl=0')
    if 'contrast' in v or 'saturation' in v:
        parts.append(f"eq=contrast={v.get('contrast',100)/100}:saturation={v.get('saturation',100)/100}")
    if v.get('vignette'):parts.append(f"vignette=angle={v['vignette']*.0105}:dither=0")
    if v.get('grain'):parts.append(f"format=yuv444p,noise=c0s={max(1,round(v['grain']*.45))}:c0_seed=73:c0f=t+u")
    if 'aspect' in v:
        a,b=map(float,v['aspect'].split(':'));ratio=a/b
        # Skip zero-sized boxes (FFmpeg interprets a zero dimension as full frame).
        h=f'max(1,round((ih-iw/{ratio})/2))'
        w=f'max(1,round((iw-ih*{ratio})/2))'
        for y in ('0','ih-h'):
            parts.append(f"drawbox=x=0:y={y}:w=iw:h='{h}':color=black:t=fill:enable='gt(h,w/{ratio})'")
        for x in ('0','iw-w'):
            parts.append(f"drawbox=x={x}:y=0:w='{w}':h=ih:color=black:t=fill:enable='gt(w,h*{ratio})'")
    return ''.join(','+p for p in parts)

def dialog(root,targets,initial,frame,commit,guide):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    w=tk.Toplevel(root);w.title('Cinematic looks');w.transient(root);w.grab_set()
    body=ttk.Frame(w,padding=12);body.pack()
    left=ttk.Frame(body);left.grid(row=0,column=0,sticky='n',padx=6)
    right=ttk.Frame(body);right.grid(row=0,column=1,sticky='n',padx=6)
    def row(parent):
        f=ttk.Frame(parent);f.pack(fill='x',pady=4);return f
    def button(f,label,fn):ttk.Button(f,text=label,command=fn).pack(side='left',padx=2)
    target=ttk.Combobox(left,state='readonly',values=[a[0] for a in targets]);target.pack(fill='x',pady=5);target.current(initial)
    canvas=tk.Canvas(left,width=512,height=288,bg='#121b29',highlightthickness=0);canvas.pack()
    time=ttk.Scale(left,from_=0,to=100,value=50);time.pack(fill='x',pady=4)
    note=tk.StringVar(w);ttk.Label(left,textvariable=note,wraplength=500).pack()
    compare=tk.BooleanVar(w)
    all_pictures=tk.BooleanVar(w)
    drafts={};current=[initial];timer=[None]
    preset=ttk.Combobox(right,values=list(PRESETS),state='readonly');preset.pack(fill='x')
    values={}
    def read():return validate({k:v.get() for k,v in values.items()})
    def remember():
        i=current[0];value=read()
        if value==targets[i][1].get('look',{}):drafts.pop(i,None)
        else:drafts[i]=value
    def preview():
        if timer[0]:w.after_cancel(timer[0]);timer[0]=None
        remember();i=current[0]
        data=dict(drafts)
        if all_pictures.get():
            for j,(_,c,*_) in enumerate(targets):
                if 'kind' not in c:data[j]=read()
        if compare.get():data[i]={}
        canvas.delete('all')
        try:
            image,seconds=frame(data,i,time.get())
            canvas.image=tk.PhotoImage(data=image,format='png')
            canvas.create_image(0,0,anchor='nw',image=canvas.image)
            note.set(f'Movie {seconds:.2f} s   ·   '+('Selected look bypassed' if compare.get() else 'Look applied')+'. Use Play sequence after saving to check motion and grain.')
        except Exception as exc:note.set('Preview unavailable. '+str(exc)[:180])
    def later(*_):
        if timer[0]:w.after_cancel(timer[0])
        timer[0]=w.after(230,preview)
    def load(raw):
        v=validate(raw)
        for key,(_,_,default) in RANGES.items():values[key].set(v.get(key,default))
        values['aspect'].set(v.get('aspect','Original'))
        preset.set(next((name for name,p in PRESETS.items() if p==v),'Custom'))
        compare.set(False);preview()
    def switch(_):
        remember();current[0]=i=target.current();all_pictures.set(False)
        load(drafts.get(i,targets[i][1].get('look',{})))
    def adjust(*_):preset.set('Custom');later()
    target.bind('<<ComboboxSelected>>',switch)
    preset.bind('<<ComboboxSelected>>',lambda _:load(PRESETS[preset.get()]))
    for key,(lo,hi,default) in RANGES.items():
        f=row(right);ttk.Label(f,text='Shake speed' if key=='speed' else key.title(),width=14).pack(side='left')
        v=values[key]=tk.IntVar(w,default)
        tk.Scale(f,from_=lo,to=hi,orient='horizontal',variable=v,showvalue=False,length=148).pack(side='left')
        ttk.Label(f,textvariable=v,width=4).pack(side='left')
        v.trace_add('write',adjust)
    ttk.Label(right,text='Frame mask').pack(anchor='w')
    values['aspect']=tk.StringVar(w,'Original')
    aspect=ttk.Combobox(right,state='readonly',values=ASPECTS,textvariable=values['aspect']);aspect.pack(fill='x')
    aspect.bind('<<ComboboxSelected>>',adjust)
    ttk.Checkbutton(right,text='Bypass selected look for comparison',variable=compare,command=preview).pack(anchor='w',pady=6)
    ttk.Checkbutton(right,text='Also apply to every main picture on save',variable=all_pictures,command=preview).pack(anchor='w')
    def file(save):
        choose=filedialog.asksaveasfilename if save else filedialog.askopenfilename
        path=choose(parent=w,filetypes=[('ReelChisel look','*.json')],defaultextension='.json')
        if not path:return
        try:
            if save:
                Path(path).write_text(json.dumps(dict(reelchisel_look=1,settings=read()),indent=2),encoding='utf8')
                note.set('Saved preset to '+path)
            else:
                data=json.loads(Path(path).read_text(encoding='utf-8-sig'))
                if not isinstance(data,dict) or data.get('reelchisel_look',data.get('editroom_look'))!=1:raise ValueError('Choose a ReelChisel look preset.')
                load(data.get('settings'))
        except (OSError,ValueError) as exc:note.set(str(exc))
    def close():
        if timer[0]:w.after_cancel(timer[0])
        w.destroy()
    def save():
        remember()
        if all_pictures.get():
            for j,(_,c,*_) in enumerate(targets):
                if 'kind' not in c:drafts[j]=read()
        if drafts:commit(drafts)
        close()
    def cancel():
        remember()
        if not drafts or messagebox.askyesno('Discard looks?','Discard unsaved look changes?',parent=w):close()
    def help_(*_):messagebox.showinfo('Cinematic looks',guide,parent=w)
    f=row(left);button(f,'Load preset',lambda:file(False));button(f,'Save preset',lambda:file(True));button(f,'Reset look',lambda:load({}))
    f=row(left);button(f,'Help (F1)',help_);button(f,'Cancel',cancel);button(f,'Apply looks',save)
    time.configure(command=later);w.protocol('WM_DELETE_WINDOW',cancel);w.bind('<F1>',help_)
    load(targets[initial][1].get('look',{}))
