"""Non-destructive tutorial cues. Coordinates are percentages of the finished picture."""
from fractions import Fraction
from pathlib import Path
import math,re,word_timing
import tkinter as tk
from tkinter import ttk,messagebox as mb,colorchooser

KIND='Tutorial'
DEFAULT=dict(duration=2.,x=50.,y=50.,start_x=18.,start_y=78.,travel=.65,click_at=.9,
             size=100.,width=14.,height=10.,zoom=1.,dim=20.,tint='#28EDFF',
             pointer=True,ripple=True,highlight=True,label='')
LIMITS=dict(duration=(.1,120),at=(0,86400),x=(0,100),y=(0,100),start_x=(0,100),start_y=(0,100),
            travel=(0,120),click_at=(0,120),size=(40,250),width=(1,100),height=(1,100),zoom=(1,3),dim=(0,80))

def make(at,**opts):
    binding=opts.pop('binding',None)
    if set(opts)-DEFAULT.keys():raise ValueError('Unknown tutorial option')
    c=dict(DEFAULT,at=at);c.update(opts)
    for k,(lo,hi) in LIMITS.items():
        v=float(c[k])
        if not lo<=v<=hi:raise ValueError(f'{k} must be between {lo} and {hi}.')
        c[k]=v
    if c['travel']>c['duration'] or (c['ripple'] and not c['travel']<=c['click_at']<c['duration']):
        raise ValueError('Finish the move before the click and leave time before the cue ends.')
    if any(type(c[k]) is not bool for k in ('pointer','highlight','ripple')):raise ValueError('Invalid cue switch')
    if not re.fullmatch('#[0-9a-fA-F]{6}',c['tint']):raise ValueError('Choose a six-digit colour.')
    if not isinstance(c['label'],str) or len(c['label'])>36 or any(x in c['label'] for x in '{}\\\r\n'):
        raise ValueError('Use a short single-line label without braces or backslashes (36 characters maximum).')
    if binding is not None:
        if not isinstance(binding,dict) or set(binding)!={'take','phrase','occurrence','nudge'} or not isinstance(binding['take'],str) or not isinstance(binding['phrase'],str):raise ValueError('Invalid word link')
        c['binding']=binding
    return dict(c,kind=KIND,path='')

def ease(v):
    v=max(0,min(1,v));return v*v*(3-2*v)

def stamp(t):
    n=round(t*100)
    return f'{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}'

HEADER="""[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
ScaledBorderAndShadow: yes
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Segoe UI,38,&H00FFFFFF,&H00FFFFFF,&H00132130,&H80000000,-1,0,0,0,100,100,0,0,1,3,2,7,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""

def rounded(x,y,w,h,r):
    r=min(r,w/2,h/2)
    pts=[]
    for a,b,start in [(x+w-r,y+r,-90),(x+w-r,y+h-r,0),(x+r,y+h-r,90),(x+r,y+r,180)]:
        for j in range(9):
            theta=math.radians(start+j*11.25)
            pts.append(f'{round(a+r*math.cos(theta))} {round(b+r*math.sin(theta))}')
    return 'm '+pts[0]+' l '+' '.join(pts[1:])

def draw(c,t,scale=1):
    x,y=c['x']*19.2,c['y']*10.8
    k=c['size']/100
    u=ease(t/c['travel']) if c['travel'] else 1
    px=round(x*u+c['start_x']*19.2*(1-u));py=round(y*u+c['start_y']*10.8*(1-u))
    color=''.join(c['tint'][j:j+2] for j in (5,3,1))
    w,h=c['width']*19.2*scale,c['height']*10.8*scale
    left,top=x-w/2,y-h/2
    def shape(path,col,alpha=0,extra=''):
        return fr'{{\an7\pos(0,0)\p1\bord0\shad0\1c&H{col}&\1a&H{alpha:02X}&{extra}}}'+path
    if c['dim']:
        for a,b,d,e in [(0,0,1920,top),(0,top+h,1920,1080),(0,top,left,top+h),(left+w,top,1920,top+h)]:
            if d>a and e>b:yield shape(rounded(a,b,d-a,e-b,0),'100900',round(255*(1-c['dim']/100)))
    def ring(path,col,weight):
        return shape(path,col,255,fr'\bord{weight}\3c&H{col}&\3a&H00&')
    if c['highlight']:
        box=rounded(left,top,w,h,14)
        yield ring(box,'231306',5);yield ring(box,color,3)
    if c['label']:
        lx=round(max(370,min(1550,x)));ly=round(max(40,min(1030,top-43 if top>85 else top+h+45)))
        yield fr'{{\an5\pos({lx},{ly})\bord5\3c&H231306&}}'+c['label']
    if c['pointer']:
        r=34*k
        yield shape(rounded(px-r,py-r,2*r,2*r,r),color,163)
    phase=(t-c['click_at'])/.45
    if c['ripple'] and 0<=phase<1:
        r=(12+46*ease(phase))*k
        yield ring(rounded(x-r,y-r,2*r,2*r,r),'45D4FF',max(1,round(5*k*(1-phase))))
    if c['pointer']:
        dx=-1 if px>1840 else 1;dy=-1 if py>960 else 1
        points=[(0,0),(7,65),(22,50),(37,79),(49,73),(34,44),(56,43)]
        coords=' '.join(f'{round(px+dx*a*k)} {round(py+dy*b*k)}' for a,b in points)
        yield shape('m '+coords.replace(f'{px} {py} ',f'{px} {py} l ',1),'FFFFFF',0,r'\bord3\3c&H211409&\3a&H00&\shad3')

def graph(source,cues,folder,fps='30',instant=False):
    if not cues:return [],source
    rate=float(Fraction(fps));filters=[];events=[]
    zoomed=[]
    for i,c in enumerate(cues):
        start=c['at'];duration=c['duration'];ramp=min(.35,duration/3)
        zoom=c['zoom']
        if zoom>1:
            if any(start<b and start+duration>a for a,b in zoomed):raise ValueError('Separate overlapping tutorial zooms or set one zoom to 1.')
            zoomed.append((start,start+duration))
            clock=str(c['elapsed']) if instant else f'(on/{rate}-{start})'
            v=f'clip(min({clock},{duration}-{clock})/{ramp},0,1)'
            z=f'(1+{zoom-1}*({v})*({v})*(3-2*({v})))'
            def axis(side,pct,far):
                pivot=pct/100
                return f"'{side}*({pivot}+({far}-{pivot})/{z})'"
            corners=':'.join(axis(side,pct,far) for a,b in [(0,0),(1,0),(0,1),(1,1)] for side,pct,far in [('W',c['x'],a),('H',c['y'],b)])
            # Pass frames outside this cue through untouched, even in long lessons.
            gate='' if instant else f":enable='gte(t,{start})*lt(t,{start+duration})'"
            filters.append(f'{source}perspective={corners}:eval=frame{gate}[zoom{i}]')
            source=f'[zoom{i}]'
        first=math.ceil(start*rate-1e-7);last=math.ceil((start+duration)*rate-1e-7)
        # ASS uses centiseconds. Put boundaries halfway between output samples.
        previous=None
        for n in ([0] if instant else range(first,last)):
            t=c['elapsed'] if instant else max(0,n/rate-start)
            z=1+(zoom-1)*ease(min(t,duration-t)/ramp)
            a,b=('0:00:00.00','0:00:02.00') if instant else (stamp(max(0,(n-.5)/rate)),stamp((n+.5)/rate))
            lines=tuple(draw(c,t,z))
            if previous is not None and lines!=previous:
                for layer,line in enumerate(previous):
                    events.append(f'Dialogue: {layer},{begin},{a},Default,,0,0,0,,{line}\n')
            if previous!=lines:begin=a
            previous=lines
        for layer,line in enumerate(previous or ()):
            events.append(f'Dialogue: {layer},{begin},{b},Default,,0,0,0,,{line}\n')
    path=Path(folder).resolve()/'tutorial.ass'
    path.write_text(HEADER+''.join(events),encoding='utf8')
    escaped=path.as_posix().replace(':',r'\:').replace("'",r"'\\\''")
    filters.append(f"{source}ass=filename='{escaped}'[guided]")
    return filters,'[guided]'

def dialog(root,initial,frame,voices,commit,help_text):
    w=tk.Toplevel(root);w.title('Tutorial pointer');w.transient(root);w.grab_set()
    main=ttk.Frame(w,padding=12);main.pack()
    left=ttk.Frame(main);left.grid(row=0,column=0,sticky='n',padx=(0,12))
    ttk.Label(left,text='Click the target. Shift-click where the pointer starts.').pack(anchor='w')
    canvas=tk.Canvas(left,width=576,height=324,highlightthickness=0,bg='#101820',cursor='crosshair')
    canvas.pack(pady=6)
    right=ttk.Frame(main);right.grid(row=0,column=1,sticky='n')
    values={}
    fields=[('at','Movie start (s)'),('duration','Duration (s)'),('travel','Move time (s)'),('click_at','Click after start (s)'),
            ('start_x','Start X (%)'),('start_y','Start Y (%)'),('x','Target X (%)'),('y','Target Y (%)'),
            ('size','Pointer size (%)'),('width','Focus width (%)'),('height','Focus height (%)'),
            ('dim','Dim outside (0–80%)'),('zoom','Zoom (1–3×)'),('label','Callout (optional)')]
    for n,(key,title) in enumerate(fields):
        ttk.Label(right,text=title).grid(row=n,column=0,sticky='w',pady=2)
        values[key]=tk.StringVar(value=str(initial[key]))
        ttk.Entry(right,width=18,textvariable=values[key]).grid(row=n,column=1)
    line=ttk.Frame(left);line.pack(fill='x')
    for key,title in [('pointer','Arrow and halo'),('ripple','Click ripple'),('highlight','Focus outline')]:
        values[key]=tk.BooleanVar(value=initial[key])
        ttk.Checkbutton(line,text=title,variable=values[key]).pack(side='left',padx=4)
    values['tint']=tk.StringVar(value=initial['tint'])
    def choose():
        color=colorchooser.askcolor(values['tint'].get(),parent=w)[1]
        if color:values['tint'].set(color);swatch.configure(bg=color)
    swatch=tk.Button(line,text='Colour',bg=initial['tint'],command=choose);swatch.pack(side='right')
    linked=[initial.get('binding')]
    state=tk.StringVar()
    def status():
        b=linked[0]
        state.set(f"Following {b['phrase'][:32]} · match {b['occurrence']} · {b['nudge']:+.3f} s" if b else 'Manual timing')
    def manual(*_):
        linked[0]=None;status()
    for key in ('at','click_at'):values[key].trace_add('write',manual)
    def read():return make(binding=linked[0],**{k:v.get() for k,v in values.items()})
    def mark(*_):
        canvas.delete('mark')
        try:
            x,y,a,b,h,v=[float(values[k].get()) for k in ('x','y','start_x','start_y','width','height')]
            x*=5.76;y*=3.24;a*=5.76;b*=3.24;h*=2.88;v*=1.62
            canvas.create_line(a,b,x,y,arrow='last',dash=(5,3),fill='#ffca46',width=3,tags='mark')
            canvas.create_rectangle(x-h,y-v,x+h,y+v,outline=values['tint'].get(),width=3,tags='mark')
            canvas.create_oval(x-4,y-4,x+4,y+4,fill='#ffca46',tags='mark')
        except (ValueError,tk.TclError):pass
    def place(event):
        prefix='start_' if event.state&1 else ''
        for key,value in [('x',event.x/5.76),('y',event.y/3.24)]:values[prefix+key].set(round(value,2))
    canvas.bind('<Button-1>',place)
    for key in ('x','y','start_x','start_y','width','height','tint'):values[key].trace_add('write',mark)
    note=tk.StringVar()
    def preview(final=False):
        try:
            c=read();at=c['at']+c['click_at'] if c['ripple'] else c['at']+min(c['travel'],c['duration']*.8)
            canvas.photo=tk.PhotoImage(data=frame(at,c if final else None),format='png')
            canvas.delete('all');canvas.create_image(0,0,anchor='nw',image=canvas.photo)
            if not final:mark()
            note.set(f'Movie {at:.2f}s   /   '+('Preview at target. Return to placement before picking a point.' if final else 'Placement view. The dashed line is a guide only.'))
            canvas.bind('<Button-1>',(lambda e:preview()) if final else place)
        except Exception as exc:note.set(str(exc)[:140])
    buttons=ttk.Frame(left);buttons.pack(fill='x',pady=5)
    ttk.Button(buttons,text='Refresh placement',command=preview).pack(side='left')
    ttk.Button(buttons,text='Preview target',command=lambda:preview(True)).pack(side='left',padx=6)
    ttk.Label(left,textvariable=note,wraplength=560).pack(anchor='w')
    if voices:
        sync=ttk.Frame(left);sync.pack(fill='x',pady=5)
        options=[f"{v['at']:.2f}s   {v.get('text','Recording')[:25]}" for v in voices]
        voice=ttk.Combobox(sync,values=options,state='readonly',width=24);voice.current(next((i for i,v in enumerate(voices) if linked[0] and v['take_id']==linked[0]['take']),0));voice.pack(side='left')
        ttk.Label(sync,text=' + seconds ').pack(side='left')
        offset=ttk.Entry(sync,width=6);offset.insert(0,'1');offset.pack(side='left')
        def align():
            try:
                start=voices[voice.current()]['at']+float(offset.get())-float(values['click_at'].get())
                if start<0:raise ValueError('Shorten Click after start to fit before the chosen word.')
                values['at'].set(round(start,4));preview()
            except ValueError as exc:note.set(str(exc))
        ttk.Button(sync,text='Align click',command=align).pack(side='left',padx=5)
        def choose_word():
            v=voices[voice.current()]
            def apply(b,follow):
                c=read();word_timing.align(c,v,b,fit=True)
                for k in ('at','travel','click_at'):values[k].set(c[k])
                linked[0]=b if follow else None
                status();preview(True)
            word_timing.picker(w,v,linked[0],apply)
        ttk.Button(sync,text='Word timing',command=choose_word).pack(side='left')
    timing=ttk.Frame(left);timing.pack(fill='x')
    ttk.Label(timing,textvariable=state).pack(side='left')
    ttk.Button(timing,text='Manual timing',command=manual).pack(side='right')
    status()
    def save():
        try:commit(read())
        except Exception as exc:mb.showerror('Tutorial pointer',str(exc),parent=w);return
        w.destroy()
    bar=ttk.Frame(main);bar.grid(row=1,column=0,columnspan=2,sticky='ew',pady=(8,0))
    help_fn=lambda *_:mb.showinfo('Tutorial pointers',help_text,parent=w)
    ttk.Button(bar,text='Help (F1)',command=help_fn).pack(side='left')
    ttk.Button(bar,text='Save cue',command=save).pack(side='right')
    ttk.Button(bar,text='Cancel',command=w.destroy).pack(side='right',padx=6)
    w.bind('<F1>',help_fn);w.bind('<Escape>',lambda _:w.destroy());preview()
