"""Editable title layers. Key times are percentages so resizing retimes the animation."""
from pathlib import Path
import math
import re
import tkinter as tk
from tkinter import ttk, colorchooser, messagebox
from tutorial import HEADER, stamp

KIND = 'Title'
FONTS = ('Segoe UI', 'Arial', 'Georgia', 'Impact', 'Consolas')
# Each key contains time, horizontal position, vertical position, scale and opacity.
PRESETS = {
    'Opening zoom': ('Centre', 106, False, [(0,50,50,85,0),(15,50,50,93,100),(85,50,50,107,100),(100,50,50,110,0)]),
    'Lower third': ('Left', 64, True, [(0,-12,82,100,0),(14,7,82,100,100),(85,7,82,100,100),(100,7,82,100,0)]),
    'Still heading': ('Centre', 96, False, [(0,50,50,100,100),(100,50,50,100,100)]),
    'Rolling credits': ('Centre', 70, False, [(0,50,140,100,100),(100,50,-40,100,100)]),
}

def number(v, low, high, name):
    if type(v) not in (int,float) or not math.isfinite(v) or not low <= v <= high:
        raise ValueError(f'{name} must be between {low} and {high}.')
    return float(v)

def make(at, duration, text, keys, font='Segoe UI', size=96, colour='#FFFFFF',
         anchor='Centre', panel=False, path='', kind=KIND):
    if type(text) is not str or not text.strip() or len(text)>2000:
        raise ValueError('Enter a title of up to 2,000 characters.')
    if re.search(r'[{}\\\x00-\x09\x0b-\x1f]',text):
        raise ValueError('Remove braces, backslashes, tabs and control characters.')
    if font not in FONTS or anchor not in ('Left','Centre','Right') or type(panel) is not bool:
        raise ValueError('Invalid title style.')
    if not isinstance(colour,str) or not re.fullmatch('#[0-9A-Fa-f]{6}',colour):
        raise ValueError('Choose a six-digit text colour.')
    if not isinstance(keys,(list,tuple)) or not 2<=len(keys)<=100:
        raise ValueError('Use 2 to 100 keyframes.')
    clean=[]
    for k in keys:
        if not isinstance(k,(list,tuple)) or len(k)!=5:
            raise ValueError('Each key needs time, X, Y, scale and opacity.')
        clean.append([number(v,*bounds) for v,bounds in zip(k,[(0,100,'Time'),(-500,500,'X'),(-500,500,'Y'),(5,400,'Scale'),(0,100,'Opacity')])])
    if clean[0][0]!=0 or clean[-1][0]!=100 or any(a[0]>=b[0] for a,b in zip(clean,clean[1:])):
        raise ValueError('Keep the first and last keys at 0 and 100, with distinct times in order.')
    return dict(kind=KIND,path='',at=number(at,0,86400,'Start'),duration=number(duration,.1,86400,'Duration'),
                text=text,keys=clean,font=font,size=number(size,12,360,'Size'),colour=colour,anchor=anchor,panel=panel)

def sample(keys, pct):
    pct=max(0,min(100,pct))
    for a,b in zip(keys,keys[1:]):
        if pct<=b[0]:
            u=(pct-a[0])/(b[0]-a[0])
            return [pct]+[x+(y-x)*u for x,y in zip(a[1:],b[1:])]

def split(c, at):
    fraction=(at-c['at'])/c['duration']*100
    mid=sample(c['keys'],fraction)
    left=[k for k in c['keys'] if k[0]<fraction]+[mid]
    right=[mid]+[k for k in c['keys'] if k[0]>fraction]
    def normalize(keys):
        start,end=keys[0][0],keys[-1][0]
        return [[100*((k[0]-start)/(end-start)),*k[1:]] for k in keys]
    return [make(**dict(c,duration=at-c['at'],keys=normalize(left))),
            make(**dict(c,at=at,duration=c['duration']-(at-c['at']),keys=normalize(right)))]

def graph(source, layers, folder, instant=False):
    events=[]
    styles=[]
    for index,c in enumerate(layers):
        if c['kind']!=KIND:continue
        colour=c['colour']
        bgr=colour[5:7]+colour[3:5]+colour[1:3]
        align={'Left':4,'Centre':5,'Right':6}[c['anchor']]
        style=f'T{index}'
        border=3 if c['panel'] else 1
        style_line=f'Style: {style},{c["font"]},{c["size"]},&H00{bgr},&H00FFFFFF,&H001A1010,&H80000000,-1,0,0,0,100,100,0,0,{border},4,0,{align},0,0,0,1\n'
        styles.append(style_line)
        keys=c['keys']
        if instant:
            k=sample(keys,100*c['elapsed']/c['duration'])
            keys=[k,k]
        def appearance(k):
            alpha=round(255*(1-k[4]/100))
            return rf'\fscx{k[3]:.5f}\fscy{k[3]:.5f}\alpha&H{alpha:02X}&'
        for a,b in zip(keys,keys[1:]):
            start,end=(0,2) if instant else [c['at']+c['duration']*k[0]/100 for k in (a,b)]
            if stamp(start)==stamp(end):continue
            move=rf'\move({19.2*a[1]:.4f},{10.8*a[2]:.4f},{19.2*b[1]:.4f},{10.8*b[2]:.4f})'
            tags=move+appearance(a)+r'\t('+appearance(b)+')'
            text=c['text'].replace('\n',r'\N')
            events.append(f'Dialogue: {index},{stamp(start)},{stamp(end)},{style},,0,0,0,,{{{tags}}}{text}\n')
    if not events:return [],source
    path=Path(folder).resolve()/'titles.ass'
    header=HEADER.replace('[Events]',''.join(styles)+'[Events]')
    path.write_text(header+''.join(events),encoding='utf8')
    escaped=path.as_posix().replace(':',r'\:').replace("'",r"'\\\''")
    return [f"{source}ass=filename='{escaped}'[titled]"],'[titled]'

def dialog(root, initial, frame, commit, help_text):
    w=tk.Toplevel(root)
    w.title('Animated titles')
    w.transient(root)
    w.grab_set()
    left=ttk.Frame(w,padding=10)
    left.grid(row=0,column=0,sticky='n')
    right=ttk.Frame(w,padding=10)
    right.grid(row=0,column=1,sticky='n')
    def field(parent,label,value,choices=None):
        row=ttk.Frame(parent)
        row.pack(fill='x',pady=2)
        ttk.Label(row,text=label,width=20).pack(side='left')
        var=tk.StringVar(w,value)
        ctl=ttk.Combobox(row,textvariable=var,values=choices,state='readonly',width=18) if choices else ttk.Entry(row,textvariable=var,width=20)
        ctl.pack(side='right',fill='x',expand=True)
        return var
    preset=field(left,'Preset to apply',next(iter(PRESETS)),tuple(PRESETS))
    ttk.Button(left,text='Apply preset (replace keys)',command=lambda:reset()).pack(fill='x')
    ttk.Label(left,text='Title text · Enter adds a line').pack(anchor='w',pady=(10,0))
    text=tk.Text(left,width=32,height=4,wrap='word',undo=True)
    text.pack(fill='x')
    text.insert('1.0',initial['text'])
    at=field(left,'Movie start (s)',initial['at'])
    duration=field(left,'Duration (s)',initial['duration'])
    font=field(left,'Font',initial['font'],FONTS)
    size=field(left,'Size at 1080p',initial['size'])
    anchor=field(left,'Text anchor',initial['anchor'],('Left','Centre','Right'))
    panel=tk.BooleanVar(w,initial['panel'])
    ttk.Checkbutton(left,text='Dark background behind text',variable=panel).pack(anchor='w')
    colour=tk.StringVar(w,initial['colour'])
    def pick():
        value=colorchooser.askcolor(colour.get(),parent=w)[1]
        if value:colour.set(value)
    ttk.Button(left,textvariable=colour,command=pick).pack(fill='x')
    ttk.Label(left,text='Click the colour above to change it.').pack(anchor='w')
    canvas=tk.Canvas(right,width=448,height=252,bg='#11202a',highlightthickness=0,cursor='crosshair')
    canvas.pack()
    ttk.Label(right,text='Click to position text. Release the slider to sample a moment.').pack()
    scrub=tk.DoubleVar(w,50)
    slider=ttk.Scale(right,from_=0,to=100,variable=scrub)
    slider.pack(fill='x',pady=3)
    keys=[list(k) for k in initial['keys']]
    line=ttk.Frame(right);line.pack(fill='x')
    box=tk.Listbox(line,height=5,width=22,exportselection=False)
    box.pack(side='left',padx=(0,8))
    fields=ttk.Frame(line);fields.pack(side='right')
    values=[field(fields,label,0) for label in ('Time (%)','X (%)','Y (%)','Scale (%)','Opacity (%)')]
    message=tk.StringVar(w)
    ttk.Label(right,textvariable=message,wraplength=460).pack(anchor='w')
    def select(k):
        scrub.set(k[0])
        for v,n in zip(values,k):v.set(str(n))
    def reload(k):
        box.delete(0,'end')
        for f in keys:box.insert('end',f'{f[0]:g}%    ({f[1]:g}, {f[2]:g})')
        if k in keys:
            box.selection_set(keys.index(k))
            box.see(keys.index(k))
        select(k)
    def reset():
        align,points,back,frames=PRESETS[preset.get()]
        keys[:]=[list(k) for k in frames]
        anchor.set(align);size.set(points);panel.set(back)
        reload(keys[1] if len(keys)>2 else keys[0])
        if len(keys)==2:
            values[0].set(50)
            interpolate()
            return
        preview()
    def read(store=False):
        k=[float(v.get()) for v in values]
        frames=sorted([f for f in keys if f[0]!=k[0]]+[k])
        if not store and k==sample(keys,k[0]):frames=keys
        c=make(float(at.get()),float(duration.get()),text.get('1.0','end-1c'),frames,font.get(),float(size.get()),colour.get(),anchor.get(),panel.get())
        if store:
            keys[:]=frames
            reload(k)
        return c,k
    def preview(store=False):
        try:
            c,k=read(store)
            elapsed=min(c['duration']-.00001,c['duration']*k[0]/100)
            canvas.image=tk.PhotoImage(data=frame(c['at']+elapsed,c),format='png')
            canvas.delete('all')
            canvas.create_image(0,0,anchor='nw',image=canvas.image)
            message.set(f"Movie {c['at']+elapsed:.2f} s  ·  "+('Key stored. ' if store else '')+'Change Time to add a key. Store edits before selecting another.')
        except (ValueError,OSError,tk.TclError) as exc:message.set(str(exc))
    def place(e):
        values[1].set(round(e.x/4.48,2));values[2].set(round(e.y/2.52,2))
        preview()
    canvas.bind('<Button-1>',place)
    def choose(_):
        if box.curselection():
            select(keys[box.curselection()[0]])
            preview()
    box.bind('<<ListboxSelect>>',choose)
    def interpolate():
        try:pct=number(float(values[0].get()),0,100,'Time')
        except ValueError as exc:message.set(str(exc));return
        box.selection_clear(0,'end')
        select(sample(keys,pct))
        preview()
    def scrub_to(_):
        values[0].set(round(scrub.get(),1))
        interpolate()
    slider.bind('<ButtonRelease-1>',scrub_to)
    slider.bind('<KeyRelease>',scrub_to)
    def remove():
        if not box.curselection():return
        i=box.curselection()[0]
        if i in (0,len(keys)-1):
            message.set('Keep the first and last keys. Change their values instead.')
            return
        keys.pop(i);reload(keys[i-1]);preview()
    def save():
        try:
            commit(read()[0])
        except ValueError as exc:message.set(str(exc));return
        w.destroy()
    bar=ttk.Frame(right);bar.pack(pady=4)
    for name,fn in [('Preview',preview),('Sample time',interpolate),('Store key',lambda:preview(True)),('Remove key',remove)]:
        ttk.Button(bar,text=name,command=fn).pack(side='left',padx=2)
    actions=ttk.Frame(w,padding=6);actions.grid(row=1,columnspan=2,sticky='ew')
    def help_(*_):messagebox.showinfo('Animated titles',help_text,parent=w)
    ttk.Button(actions,text='Help (F1)',command=help_).pack(side='left')
    ttk.Button(actions,text='Save title',command=save).pack(side='right')
    ttk.Button(actions,text='Cancel',command=w.destroy).pack(side='right')
    w.bind('<F1>',help_)
    w.bind('<Escape>',lambda _:w.destroy())
    reload(keys[0])
    values[0].set(50)
    interpolate()
