"""Visual transforms shared by the canvas, movie export and reviewed agent edits."""
import math
from copy import deepcopy

CURVES=('Linear','Ease in','Ease out','Smooth')
LIMITS=((0,100),(-200,300),(-200,300),(5,500),(-1080,1080),(0,100))
FIELDS=('Time %','Centre X %','Centre Y %','Scale %','Angle °','Opacity %')

def validate(keys,curve='Linear'):
    if curve not in CURVES:raise ValueError('Choose a motion curve.')
    if not isinstance(keys,list) or not 2<=len(keys)<=64:raise ValueError('Use 2 to 64 motion keys.')
    last=-1
    for row in keys:
        if not isinstance(row,list) or len(row)!=6:raise ValueError('Each motion key needs six numbers.')
        for label,v,(lo,hi) in zip(FIELDS,row,LIMITS):
            if type(v) not in (int,float) or not lo<=v<=hi:raise ValueError(f'{label} must be between {lo} and {hi}.')
        if row[0]<=last:raise ValueError('Key times must increase.')
        last=row[0]
    if keys[0][0]!=0 or last!=100:raise ValueError('Keep keys at 0 and 100 percent.')
    return dict(transforms=deepcopy(keys),curve=curve)

def check(c):
    if 'transforms' in c:validate(c['transforms'],c.get('curve','Linear'))
    elif 'curve' in c:raise ValueError('Supply motion keys with the curve.')

def ease(t,curve):
    return {'Linear':t,'Ease in':t*t,'Ease out':t*(2-t),'Smooth':t*t*(3-2*t)}[curve]

def sample(keys,t,curve):
    t=max(0,min(100,t))
    for a,b in zip(keys,keys[1:]):
        if t<=b[0]:
            f=ease((t-a[0])/(b[0]-a[0]),curve)
            return [t]+[x+(y-x)*f for x,y in zip(a[1:],b[1:])]

def split(c,left,right,fraction):
    if 'transforms' not in c:return
    keys=c['transforms'];curve=c.get('curve','Linear')
    cut=100*fraction
    for part,lo,hi in ((left,0,cut),(right,cut,100)):
        times=[lo]+[k[0] for k in keys if lo<k[0]<hi]+[hi]
        part['transforms']=[[100*(t-lo)/(hi-lo),*sample(keys,t,curve)[1:]] for t in times]
        part['transforms'][-1][0]=100

def expression(keys,j,curve,time):
    if isinstance(time,(float,int)):return str(sample(keys,time,curve)[j])
    if all(k[j]==keys[0][j] for k in keys):return str(keys[0][j])
    steps=[f'st(0,clip({time},0,100))',f'st(1,{keys[0][j]})']
    for a,b in zip(keys,keys[1:]):
        f={'Linear':'ld(2)','Ease in':'ld(2)^2','Ease out':'ld(2)*(2-ld(2))','Smooth':'ld(2)^2*(3-2*ld(2))'}[curve]
        steps.extend([f'st(2,clip((ld(0)-{a[0]})/{b[0]-a[0]},0,1))',f'st(1,ld(1)+({b[j]-a[j]})*{f})'])
    return '('+';'.join(steps+['ld(1)'])+')'

def transform(c,size,fps,duration,instant=None,tag='main'):
    """Project padded corners once per frame. Transparent outer pixels prevent edge smearing."""
    check(c)
    w,h=map(int,size.split(':'))
    def expr(j,n):
        time=instant if instant is not None else f'{n}*100/({fps})/{duration}'
        return expression(c['transforms'],j,c.get('curve','Linear'),time)
    x,y,s,r=[expr(j,'on') for j in range(1,5)]
    corners=[]
    for dx,dy in [(-1,-1),(1,-1),(-1,1),(1,1)]:
        corners.extend([f"'2+{w}*({x})/100+({s})/200*({dx}*W*cos(({r})*PI/180)-({dy})*H*sin(({r})*PI/180))'",
                        f"'2+{h}*({y})/100+({s})/200*({dx}*W*sin(({r})*PI/180)+({dy})*H*cos(({r})*PI/180))'"])
    chain=f'format=rgba,pad={w+4}:{h+4}:(ow-iw)/2:(oh-ih)/2:color=black@0,format=gbrap,perspective='+':'.join(corners)+f':sense=destination:eval=frame,crop={w}:{h}:2:2'
    if any(k[5]!=100 for k in c['transforms']):
        opacity=expr(5,'N')
        chain+=f",split=3[{tag}rgb][{tag}a][{tag}f];[{tag}a]alphaextract[{tag}mask];[{tag}f]scale=2:2,format=gray,geq=lum='255*({opacity})/100',scale={w}:{h}:flags=neighbor[{tag}fade];[{tag}mask][{tag}fade]blend=all_mode=multiply[{tag}alpha];[{tag}rgb][{tag}alpha]alphamerge"
    return chain

def picture(c,size,fps,instant=None):
    if 'transforms' not in c:return ''
    effect=transform(c,size,fps,c['end']-c['start'],instant)
    return ',split[bg][fg];[bg]drawbox=color=black:t=fill[black];[fg]'+effect+'[moving];[black][moving]overlay=shortest=1'

def presets(x,y):
    a=[0,x,y,100,0,100]
    return {'Hold':[a,[100,*a[1:]]],
            'Cinematic push-in':[a,[100,x,y,125,0,100]],
            'Slow pan':[[0,x+8,y,120,0,100],[100,x-8,y,120,0,100]],
            'Slide in':[[0,-55,y,100,0,0],[30,x,y,100,0,100],[100,x,y,100,0,100]],
            'Inset to full frame':[[0,80,77,32,0,100],[35,80,77,32,0,100],[100,50,50,100,0,100]],
            'Fade and turn':[[0,x,y,70,-15,0],[100,x,y,100,0,100]]}

def diamonds(canvas,c,x,width,y,tag=()):
    for k in c.get('transforms',[]):
        p=x+width*k[0]/100
        canvas.create_polygon(p,y-3,p+3,y,p,y+3,p-3,y,fill='#ffdf87',outline='#392711',tags=tag,state='disabled')

_clipboard=None

def dialog(root,targets,initial,geometry,frame,commit,guide):
    import tkinter as tk
    from tkinter import ttk,messagebox
    w=tk.Toplevel(root);w.title('Visual motion');w.transient(root);w.grab_set()
    body=ttk.Frame(w,padding=12);body.pack()
    left=ttk.Frame(body);left.grid(row=0,column=0,sticky='n',padx=6)
    right=ttk.Frame(body);right.grid(row=0,column=1,sticky='n',padx=6)
    def button(parent,label,fn):
        ttk.Button(parent,text=label,command=fn).pack(side='left',padx=2)
    def line(parent):
        f=ttk.Frame(parent);f.pack(fill='x',pady=4);return f
    target=ttk.Combobox(left,values=[v[0] for v in targets],state='readonly')
    target.pack(fill='x',pady=5);target.current(initial)
    canvas=tk.Canvas(left,width=512,height=288,bg='#101827',highlightthickness=0,cursor='hand2');canvas.pack()
    slider=ttk.Scale(left,from_=0,to=100);slider.pack(fill='x',pady=4)
    ttk.Label(left,text='Drag the centre to move, the square to resize or the circle to rotate.').pack()
    note=tk.StringVar(w)
    ttk.Label(left,textvariable=note,wraplength=500).pack(pady=6)
    preset=ttk.Combobox(right,values=list(presets(50,50)),state='readonly',width=19);preset.current(1)
    preset.pack(fill='x')
    curve=ttk.Combobox(right,values=CURVES,state='readonly')
    box=tk.Listbox(right,height=5,exportselection=False);fields=[]
    grid=ttk.Frame(right)
    for j,label in enumerate(FIELDS):
        ttk.Label(grid,text=label).grid(row=j,column=0,sticky='w')
        v=tk.StringVar(w);fields.append(v)
        ttk.Entry(grid,textvariable=v,width=14).grid(row=j,column=1,pady=1)
    drafts={};state={};drag={};handles={}
    def read():
        row=[float(v.get()) for v in fields]
        validate([[0,*row[1:]],[100,*row[1:]]])
        if not 0<=row[0]<=100:raise ValueError('Time must be 0 to 100.')
        return row
    def write(row):
        for v,n in zip(fields,row):v.set(f'{n:.10g}')
        slider.set(row[0])
        state['shown']=[v.get() for v in fields]
    def outline(row):
        canvas.delete('guide')
        _,x,y,s,r,_=row
        x*=5.12;y*=2.88
        a=math.radians(r);cs=math.cos(a);sn=math.sin(a)
        dx,dy=[v*s/200 for v in state['dims']]
        def pt(u,v):return x+u*cs-v*sn,y+u*sn+v*cs
        points=[pt(-dx,-dy),pt(dx,-dy),pt(dx,dy),pt(-dx,dy)]
        canvas.create_polygon(*points,outline='#4de4ff',fill='',width=2,tags='guide')
        handles.clear()
        for k,(u,v) in [('move',(x,y)),('size',pt(dx,dy)),('turn',pt(0,-dy-20))]:
            u=max(9,min(503,u));v=max(9,min(279,v))
            while any(math.hypot(u-a,v-b)<25 for a,b in handles.values()):
                u+=28 if u<256 else -28
            handles[k]=(u,v)
            draw=canvas.create_rectangle if k=='size' else canvas.create_oval
            draw(u-7,v-7,u+7,v+7,fill='#ffcf54' if k=='turn' else '#42ddff',outline='#102236',width=2,tags='guide')
        canvas.create_text(*handles['move'],text='+',fill='#102236',tags='guide')
    def show(t):
        row=sample(state['keys'],t,curve.get());write(row)
        box.delete(0,'end')
        for j,k in enumerate(state['keys']):
            box.insert('end',f'◆ {k[0]:.3g}%    scale {k[3]:.4g}%    {k[4]:.4g}°')
            if abs(k[0]-t)<1e-7:box.selection_set(j);box.see(j)
        canvas.delete('all')
        try:
            data=validate(state['keys'],curve.get()) if state['enabled'] else {}
            image,seconds=frame(drafts | {state["i"]:data},state["i"],t)
            canvas.image=tk.PhotoImage(data=image,format='png')
            canvas.create_image(0,0,anchor='nw',image=canvas.image)
            note.set(f'Movie {seconds:.2f} s   ·   {t:.2f}%   ·   '+('Motion active' if data else 'Original placement')+'. Type values and Store key, or drag a handle.')
        except Exception as exc:note.set('Preview unavailable. '+str(exc)[:150])
        outline(row)
    def apply(keys,mode,t):
        try:data=validate(keys,mode)
        except ValueError as exc:note.set(str(exc));return False
        drafts[state['i']]=data
        state.update(keys=data['transforms'],enabled=True)
        curve.set(mode);show(t);return True
    def store():
        try:row=read()
        except ValueError as exc:note.set(str(exc));return False
        keys=[k for k in state['keys'] if abs(k[0]-row[0])>1e-7]+[row]
        return apply(sorted(keys),curve.get(),row[0])
    def pending():
        return [v.get() for v in fields]!=state['shown']
    def load(i):
        c=targets[i][1]
        x,y,width,height=geometry(c)
        data=drafts.get(i,c)
        state.update(i=i,dims=(width,height),options=presets(x,y),enabled=bool(data.get('transforms')))
        factor=max(512/width,288/height)
        state['options']['Inset to full frame']=[[t,u,v,s*factor,r,a] for t,u,v,s,r,a in state['options']['Inset to full frame']]
        state['keys']=data.get('transforms',state['options']['Hold'])
        curve.set(data.get('curve','Linear'));show(0)
    def switch(_):
        if pending() and not store():target.current(state['i']);return
        load(target.current())
    def preset_apply():
        keys=state['options'][preset.get()]
        if any(k[3]>500.000001 for k in keys):
            note.set('Increase the base width in Tracks or choose Fill 16:9. This expansion needs more than 500% scale.')
            return
        apply([[t,x,y,min(500,s),r,a] for t,x,y,s,r,a in keys],'Smooth',0)
    def remove():
        drafts[state['i']]={};load(state['i'])
    def delete():
        if not box.curselection():return
        j=box.curselection()[0]
        if j in (0,len(state['keys'])-1):note.set('Keep both endpoints. Remove motion clears the entire animation.');return
        keys=state['keys'][:];keys.pop(j);apply(keys,curve.get(),keys[j-1][0])
    def copy():
        global _clipboard
        if pending() and not store():return
        _clipboard=validate(state['keys'],curve.get());note.set('Motion copied for this session.')
    def paste():
        if not _clipboard:note.set('Copy motion first.');return
        apply(_clipboard['transforms'],_clipboard['curve'],0)
    def seek(t):
        if pending() and not store():return
        show(t)
    def change_curve(_):
        if pending():store()
        else:apply(state['keys'],curve.get(),slider.get())
    def start(e):
        drag.clear()
        try:row=read()
        except ValueError as exc:note.set(str(exc));return
        for k,(x,y) in reversed(list(handles.items())):
            if math.hypot(e.x-x,e.y-y)<=14:
                drag.update(kind=k,row=row,x=e.x,y=e.y);break
    def move(e):
        if not drag:return
        row=drag['row'][:];x=row[1]*5.12;y=row[2]*2.88
        if drag['kind']=='move':
            row[1]+= (e.x-drag['x'])/5.12;row[2]+=(e.y-drag['y'])/2.88
        elif drag['kind']=='size':
            row[3]*=math.hypot(e.x-x,e.y-y)/max(1,math.hypot(drag['x']-x,drag['y']-y))
        else:
            row[4]+=math.remainder(math.degrees(math.atan2(e.y-y,e.x-x)-math.atan2(drag['y']-y,drag['x']-x)),360)
        row=[max(lo,min(hi,v)) for v,(lo,hi) in zip(row,LIMITS)]
        write(row);outline(row)
    def end(e):
        if drag:
            moved=(e.x,e.y)!=(drag['x'],drag['y'])
            move(e);drag.clear()
            if moved:store()
    def save():
        if pending() and not store():return
        if drafts:commit(drafts)
        w.destroy()
    def cancel():
        if not (drafts or pending()) or messagebox.askyesno('Discard motion?','Discard unsaved motion changes?',parent=w):w.destroy()
    def help_(*_):messagebox.showinfo('Visual motion',guide,parent=w)
    button(line(right),'Apply preset (replace keys)',preset_apply)
    ttk.Label(right,text='Easing between keys').pack(anchor='w');curve.pack(fill='x')
    box.pack(fill='x',pady=4);grid.pack()
    row=line(right);button(row,'Store key',store);button(row,'Delete key',delete)
    row=line(left);button(row,'Copy motion',copy);button(row,'Paste motion',paste);button(row,'Remove motion',remove)
    row=line(body.master);button(row,'Help (F1)',help_);button(row,'Cancel',cancel);button(row,'Save motion',save)
    target.bind('<<ComboboxSelected>>',switch)
    curve.bind('<<ComboboxSelected>>',change_curve)
    box.bind('<<ListboxSelect>>',lambda _:seek(state['keys'][box.curselection()[0]][0]) if box.curselection() else None)
    for event in ('<ButtonRelease-1>','<KeyRelease>'):slider.bind(event,lambda _:seek(round(slider.get(),4)))
    canvas.bind('<Button-1>',start);canvas.bind('<B1-Motion>',move);canvas.bind('<ButtonRelease-1>',end)
    w.protocol('WM_DELETE_WINDOW',cancel);w.bind('<F1>',help_)
    load(initial)
