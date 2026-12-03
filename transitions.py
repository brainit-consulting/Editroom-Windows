"""Duration-preserving transitions attached to the outgoing clip."""
import tkinter as tk
from tkinter import ttk,messagebox
from fractions import Fraction

EFFECTS={
    'Cut (instant)':None, 'Cross dissolve':'fade', 'Dip to black':'fadeblack',
    'Dip to white':'fadewhite', 'Film dissolve':'dissolve',
    'Wipe left':'wipeleft','Wipe right':'wiperight','Wipe up':'wipeup','Wipe down':'wipedown',
    'Slide left':'slideleft','Slide right':'slideright','Slide up':'slideup','Slide down':'slidedown',
    'Circle open':'circleopen','Circle close':'circleclose','Open from center':'vertopen',
    'Zoom in':'zoomin','Pixelate':'pixelize','Radial wipe':'radial','Smooth left':'smoothleft',
}
LABEL={v:k for k,v in EFFECTS.items()}

def spec(effect,seconds):
    if effect not in LABEL:raise ValueError('Unknown transition')
    if not .04<=seconds<=5:raise ValueError('Choose 0.04 to 5 seconds')
    return dict(effect=effect,seconds=seconds) if effect else None

def video(run,folder,rows,counts,fps,quality):
    rate=Fraction(fps)
    lengths=[]
    for i,c in enumerate(rows[:-1]):
        t=c.get('transition')
        if not t:
            lengths.append(0)
            continue
        spec(t['effect'],t['seconds'])
        # Never overlap adjacent transitions or change the number of frames.
        lengths.append(min(max(2,round(t['seconds']*rate)),counts[i],counts[i+1]))
    if not any(lengths):return None
    args=['ffmpeg','-v','error','-filter_complex_threads','2']
    filters=[]
    for i,count in enumerate(counts):
        args+=['-i',str(folder/f'{i}.mov')]
        before=lengths[i-1]//2 if i else 0
        after=(lengths[i]+1)//2 if i<len(lengths) else 0
        filters.append(f'[{i}:v]settb=AVTB,setpts=PTS-STARTPTS,tpad=start={before}:stop={after}:start_mode=clone:stop_mode=clone[v{i}]')
    current='v0'
    frames=0
    for i,n in enumerate(lengths):
        frames+=counts[i]
        if n:
            effect=rows[i]['transition']['effect']
            operation=f'xfade=transition={effect}:duration={float(n/rate):.9f}:offset={float((frames-n//2)/rate):.9f}'
        else:
            operation='concat=n=2:v=1:a=0'
        tail=(lengths[i+1]+1)//2 if i+1<len(lengths) else 0
        expected=frames+counts[i+1]+tail
        filters.append(f'[{current}][v{i+1}]{operation},fps={fps}:eof_action=pass,tpad=stop=2:stop_mode=clone,trim=end_frame={expected},settb=AVTB,setpts=N/({float(rate)}*TB)[j{i}]')
        current=f'j{i}'
    result=folder/'picture.mov'
    run(args+['-filter_complex',';'.join(filters),'-map',f'[{current}]','-frames:v',str(sum(counts)),
              '-c:v','libx264','-crf',str(quality),'-preset','veryfast','-pix_fmt','yuv420p',str(result)])
    return result

def dialog(root,rows,index,refresh,help_text,preview):
    if index>=len(rows)-1:raise ValueError('Select a clip with another clip after it.')
    w=tk.Toplevel(root)
    w.title('Transitions')
    w.transient(root)
    w.grab_set()
    current=rows[index].get('transition') or {}
    name=tk.StringVar(value=LABEL[current['effect']] if current else 'Cross dissolve')
    seconds=tk.StringVar(value=str(current.get('seconds',.6)))
    every=tk.BooleanVar()
    ttk.Label(w,text=f'After clip {index+1}   →   clip {index+2}',font=('Segoe UI',15,'bold')).pack(pady=10)
    ttk.Combobox(w,textvariable=name,values=list(EFFECTS),state='readonly',width=32).pack(padx=20)
    ttk.Label(w,text='Duration in seconds').pack(pady=4)
    ttk.Entry(w,textvariable=seconds).pack()
    ttk.Checkbutton(w,text='Replace transitions at every cut',variable=every).pack(pady=10)
    ttk.Label(w,text='Picture only. Timing stays fixed. Use Play sequence to review.').pack(padx=14)
    def apply():
        value=spec(EFFECTS[name.get()],float(seconds.get()))
        for i in range(len(rows)-1) if every.get() else [index]:
            if value:rows[i]['transition']=value.copy()
            else:rows[i].pop('transition',None)
        w.destroy()
        refresh(index)
    ttk.Button(w,text='Preview this cut',command=lambda:preview(index,spec(EFFECTS[name.get()],float(seconds.get())))).pack(pady=6)
    ttk.Button(w,text='Apply transition',command=apply).pack(pady=8)
    def explain(*_):messagebox.showinfo('Transitions',help_text,parent=w)
    w.bind('<F1>',explain)
    ttk.Button(w,text='Help (F1)',command=explain).pack(pady=5)
