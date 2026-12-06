"""Shared button surfaces. Keep native Tk commands, keyboard bindings and focus."""
import math, action_icons
import tkinter as tk
from tkinter import font,ttk

def surface(root,width,height,accent=False,state='normal'):
    image=tk.PhotoImage(master=root,width=width,height=height)
    pressed=state=='pressed'
    dx,dy=(2,2) if pressed else (0,0)
    face=('#d6ff54' if accent else '#e2efec')
    if state=='hover':face='#e6ff9b' if accent else '#f4fffc'
    if state=='disabled':face='#bac5c5'
    if pressed:face='#b5db40' if accent else '#b9d5ce'
    if accent=='dark':
        face={'normal':'#252a30','hover':'#384047','pressed':'#15181c','disabled':'#191c20','focus':'#30383d'}[state]
    edge='#d6ff54' if state=='focus' else '#41484f' if accent=='dark' else '#698d87'
    def rect(x,y,w,h,r,color):
        for j in range(h):
            d=max(0,r-min(j+.5,h-j-.5))
            inset=round(r-math.sqrt(max(0,r*r-d*d)))
            image.put(color,to=(x+inset,y+j,x+w-inset,y+j+1))
    w,h=width-4,height-5
    if accent=='dark':
        rect(3,4,w,h,7,'#090b0c')
        rect(dx,dy,w,h,7,edge)
        rect(dx+1,dy+1,w-2,h-2,6,'#495057' if not pressed else face)
        rect(dx+1,dy+2,w-2,h-4,6,face)
        return image
    rect(4,5,w,h,6,'#0c141a')
    rect(3,4,w,h,6,'#374953')
    rect(dx,dy,w,h,6,edge)
    rect(dx+1,dy+1,w-2,h-2,5,'#83a49d')
    rect(dx+1,dy+1,w-2,h-4,5,'#ffffff' if not pressed else '#70938b')
    rect(dx+1,dy+2,w-2,h-5,5,face)
    return image

def install(root):
    cache={}
    def images(width,height,accent=False):
        key=(width,height,accent)
        if key not in cache:
            cache[key]={state:surface(root,width,height,accent,state) for state in ('normal','hover','pressed','focus','disabled')}
        return cache[key]
    root.button_images=cache
    style=ttk.Style(root)
    tiles=images(32,32)
    style.element_create('ReelChisel.surface','image',tiles['normal'],
        ('disabled',tiles['disabled']),('pressed',tiles['pressed']),('focus',tiles['focus']),
        ('active',tiles['hover']),border=(9,9,13,14),sticky='nsew')
    style.layout('ReelChisel.TButton',[('ReelChisel.surface',dict(sticky='nsew',children=[
        ('Button.padding',dict(sticky='nsew',children=[('Button.label',dict(sticky='nsew'))]))]))])
    style.configure('ReelChisel.TButton',padding=(10,6,14,10),foreground='#10282b',anchor='center',font=('Segoe UI',10))
    style.map('ReelChisel.TButton',foreground=[('disabled','#536563')],padding=[('pressed',(12,8,12,8))])

    style.configure('ReelChisel.TButton',padding=(4,0,6,1),background='#f0f0f0')
    style.map('ReelChisel.TButton',padding=[('pressed',(6,2,4,0))])
    def mapped(event):
        w=event.widget
        if isinstance(w,ttk.Button):
            try:bg=w.master.cget('background')
            except tk.TclError:bg='#f0f0f0'
            name='Panel'+str(abs(hash(str(bg))))+'.ReelChisel.TButton'
            style.configure(name,background=bg)
            w.configure(style=name,cursor='hand2')
            return
        if not isinstance(w,tk.Button) or getattr(w,'rounded',False):return
        w.rounded=True
        try:bg=w.master.cget('background')
        except tk.TclError:bg='SystemButtonFace'
        f=font.Font(root=root,font=w.cget('font'))
        width=max(43,f.measure(w.cget('text'))+19)
        if w.cget('textvariable'):width=max(width,f.measure('Agents · Off')+22)
        main=w.winfo_toplevel()==root
        dark=main and w.cget('text') not in ('Export MP4','+ Add to timeline')
        if main and w.cget('text') in ('Remove from library','Keep in library','Add B-roll','Add image overlay','+ Add to timeline'):
            width=max(205,f.measure('Remove from library')+26)
        if main and w.cget('text') in ('Library','OBS recordings','Record…','Rough cut…'):
            width=max(116,f.measure('OBS recordings')+18)
        if getattr(w,'tool_tile',False):width=max(width,f.measure('Transitions')+26)
        if w.cget('text') in ('Remove from library','Keep in library'):width=max(width,f.measure('Remove from library')+22)
        faces=images(width,max(35,f.metrics('linespace')+15),'dark' if dark else main or w.cget('background')=='#98e4d3')
        icon=w.cget('text') if getattr(w,'action_icon',False) else None
        tile=w.cget('text') if getattr(w,'tool_tile',False) else None
        if tile in action_icons.tiles:
            height=max(37,f.metrics('linespace')+18)
            width=f.measure('Transitions')+2*(height-4)
            key=('tile',tile,width,height)
            if key not in cache:
                cache[key]={}
                for state,base in images(width,height,'dark').items():
                    face=base.copy()
                    action_icons.stamp(face,tile,state,True)
                    cache[key][state]=face
            faces=cache[key]
        if icon:
            side=max(41,f.metrics('linespace')+19)
            key=(icon,side)
            if key not in cache:
                cache[key]={}
                for state,base in images(side+3,side,'dark' if dark else False).items():
                    face=base.copy()
                    action_icons.stamp(face,icon,state,dark)
                    cache[key][state]=face
            faces=cache[key]
        w.configure(image=faces['normal'],compound='none' if icon else 'center',background=bg,activebackground=bg,
                    foreground='#f6f7f2' if dark else '#101214',activeforeground='white' if dark else '#101214',borderwidth=0,
                    highlightthickness=0,relief='flat',overrelief='flat',padx=0,pady=0,cursor='hand2')
        def paint(state):
            if w.winfo_exists():
                if w.cget('state')=='disabled':state='disabled'
                elif state in ('normal','hover') and w.focus_get()==w:state='focus'
                w.configure(image=faces[state])
        for event,state in [('<Enter>','hover'),('<Leave>','normal'),('<ButtonPress-1>','pressed'),
                            ('<ButtonRelease-1>','hover'),('<FocusIn>','focus'),('<FocusOut>','normal'),
                            ('<KeyPress-space>','pressed'),('<KeyRelease-space>','normal')]:
            w.bind(event,lambda _,s=state:paint(s),add='+')
    root.bind_all('<Map>',mapped,add='+')


def wrap(frame,pairs=False):
    # Keep the existing controls and their keyboard order as the window resizes.
    items=frame.winfo_children()
    for item in items:item.pack_forget()
    def arrange(event=None):
        width=frame.winfo_width()
        if width<2:return
        x=y=height=0
        step=2 if pairs else 1
        for i in range(0,len(items),step):
            group=items[i:i+step]
            w=sum(item.winfo_reqwidth()+7 for item in group)
            h=max(item.winfo_reqheight()+4 for item in group)
            if x and x+w>width:
                y+=height
                x=height=0
            for item in group:
                item.place(x=x+2,y=y+2)
                x+=item.winfo_reqwidth()+7
            height=max(height,h)
        if int(frame.cget('height'))!=y+height:frame.configure(height=y+height)
    frame.configure(height=42)
    frame.bind('<Configure>',arrange,add='+')
    for item in items:item.bind('<Map>',lambda _:frame.after_idle(arrange),add='+')
    frame.after_idle(arrange)
