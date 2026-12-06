from storage import settings_root
import looks
import motion_keys as mk
import controls,media_shelf,action_icons
import scenes,transitions,tracks,updates
import narration
from copy import deepcopy
import word_timing
import tutorial, titles, captions
import helpguide, agents_ui
import tkinter as t, json, subprocess as sp, os, tempfile, threading, queue
from tkinter import filedialog as fd, messagebox as mb
from pathlib import Path
import sys, uuid, time

WORKSPACE = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
from fractions import Fraction

def run(args):
    if sum(len(str(v)) for v in args)>22000 and any(v in args for v in ('-vf','-filter_complex')):
        with tempfile.TemporaryDirectory() as folder:
            args=list(args)
            for flag in ('-vf','-filter_complex'):
                if flag in args:
                    i=args.index(flag)
                    path=Path(folder)/(flag+'.txt')
                    path.write_text(args[i+1],encoding='utf8')
                    args[i:i+2]=['-/'+flag[1:],str(path)]
            return sp.check_output(args,stderr=sp.STDOUT,creationflags=sp.CREATE_NO_WINDOW)
    return sp.check_output(args,stderr=sp.STDOUT,creationflags=sp.CREATE_NO_WINDOW)

def clip(path):
    d=json.loads(run(['ffprobe','-v','error','-show_format','-show_streams','-of','json',path]))
    if not any(s['codec_type']=='video' for s in d['streams']):
        raise ValueError('Select a video file')
    if tracks.image(path):return dict(path=path,start=0,end=5.,audio=False,volume=1,motion='Still')
    result=dict(path=path,start=0,end=float(d['format']['duration']),audio=any(s['codec_type']=='audio' for s in d['streams']),volume=1)
    if Path(path).name=='Recording.mp4':
        try:
            marks=json.loads(Path(path).with_name('markers.json').read_text(encoding='utf8'))
            if isinstance(marks,list):
                result['highlights']=[v for v in marks if type(v) in (int,float) and 0<=v<result['end']]
        except (OSError,ValueError):pass
    return result

GRADE = [('Brightness',-1,1,0),('Contrast',0,2,1),('Saturation',0,3,1)]

def grade_filter(c):
    options=[]
    for name,low,high,default in GRADE:
        value=float(c.get('grade',{}).get(name,default))
        if not low<=value<=high:
            raise ValueError('Invalid '+name)
        options.append(name.lower()+'='+str(value))
    return 'eq='+':'.join(options) if c.get('grade') else 'null'

RATES=('24','25','30','50','60','24000/1001','30000/1001','60000/1001')
QUALITY={'High':18,'Balanced':23,'Compact':28}

def fades(c,audio=False):
    duration=c['end']-c['start']
    lengths=[float(c.get(key,0)) for key in ('fade_in','fade_out')]
    if any(not 0<=v<=3600 for v in lengths):
        raise ValueError('Fade lengths must be between 0 and 3600 seconds')
    scale=min(1,duration/sum(lengths)) if sum(lengths) else 1
    prefix='afade' if audio else 'fade'
    result=''
    for direction,length in zip(('in','out'),lengths):
        length*=scale
        if length:
            start=0 if direction=='in' else max(0,duration-length)
            result+=f',{prefix}=t={direction}:st={start}:d={length}'
    return result

def render(rows,out,size="1920:1080",fps='30',quality='High',voices=(),layers=()):
    if not rows:raise ValueError('Add a photo or video before exporting.')
    layers=[tracks.make(**c) for c in layers]
    # A secondary video can keep FFmpeg's overlay graph alive past the main edit.
    # Clip only the render copy, so extending the main sequence restores the tail.
    limit=[]
    if any(c['kind']=='B-roll' for c in layers):
        end=tracks.length(rows)
        layers=[dict(c,duration=min(c['duration'],end-c['at'])) if c['kind']=='B-roll' else c
                for c in layers if c['kind']!='B-roll' or c['at']<=end-.001]
        limit=['-t',str(end)]
    issues=scenes.sync(rows,voices)+word_timing.sync(layers,voices)
    if issues:raise ValueError(' '.join(issues))
    if any(c.get('binding') and c['at']+c['duration']>tracks.length(rows)+.00001 for c in layers):
        raise ValueError('A linked pointer ends outside the movie. Shorten it or move the narration.')
    if fps not in RATES or quality not in QUALITY:
        raise ValueError('Unsupported export settings')
    with tempfile.TemporaryDirectory(dir=WORKSPACE) as tmp:
        folder=Path(tmp)
        # Keep video and full-range JPEG frames in one output colour format.
        # A mid-sequence pixel format change can restart or stall the overlay graph.
        # Round cumulative cut positions so fractional frames do not accumulate.
        rate=Fraction(fps)
        elapsed=Fraction(0)
        counts=[]
        frames=0
        for i,c in enumerate(rows):
            elapsed+=Fraction(str(c['end']))-Fraction(str(c['start']))
            stop=max(frames+1,round(elapsed*rate))
            duration=str(float((stop-frames)/rate))
            counts.append(stop-frames)
            frames=stop
            still=tracks.image(c['path'])
            motion=tracks.motion(c,size,fps,counts[-1]) if still else ''
            args=['ffmpeg','-v','error']+([] if still else ['-ss',str(c['start'])])+['-i',c['path']]
            if not c['audio']:
                args+=['-f','lavfi','-i','anullsrc']
            run(args+['-map','0:v:0','-map','0:a:0' if c['audio'] else '1:a:0','-t',duration,
                '-vf',grade_filter(c)+f',scale={size}:force_original_aspect_ratio=decrease:force_divisible_by=2:out_range=tv:out_color_matrix=bt709,pad={size}:(ow-iw)/2:(oh-ih)/2,setsar=1{motion},format=yuv420p,setparams=range=limited:colorspace=bt709:color_primaries=bt709:color_trc=bt709,tpad=stop_mode=clone:stop_duration={duration if still and not motion else 1},fps={fps}'+mk.picture(c,size,fps)+looks.filters(c,fps)+fades(c),
                '-af','volume='+str(c['volume'])+',apad'+fades(c,True),'-ar','48000','-ac','2','-c:a','pcm_s16le','-c:v','libx264','-preset','veryfast','-crf',str(QUALITY[quality]),'-pix_fmt','yuv420p',str(folder/f'{i}.mov')])
        (folder/'list.txt').write_text(''.join(f'file {i}.mov\n' for i in range(len(rows))))
        picture=transitions.video(run,folder,rows,counts,fps,QUALITY[quality])
        inputs=['-i',str(picture)] if picture else []
        mapping=narration.mix(voices,1 if picture else 0,layers,size,QUALITY[quality],folder,fps)
        if picture and not voices and not layers:mapping=['-map','1:v:0','-map','0:a:0']
        # Windows rename refuses an existing destination, including a late collision.
        destination=Path(out).resolve()
        with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
            complete=Path(staging)/'complete.mp4'
            run(['ffmpeg','-v','error','-n','-f','concat','-i',str(folder/'list.txt'),*inputs,*mapping,*limit,*([] if voices or layers else ['-c:v','copy']),'-c:a','aac','-b:a','192k','-movflags','+faststart',str(complete)])
            complete.rename(destination)

def write_project(destination,rows):
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent,delete=False) as f:
            temporary=Path(f.name)
            f.write(json.dumps(rows,indent=2).encode())
            f.flush()
            os.fsync(f.fileno())
        # Windows may briefly hold a newly written recovery file open.
        for delay in (0,.025,.05,.1,.2,.4):
            if delay:time.sleep(delay)
            try:
                temporary.replace(destination)
                break
            except PermissionError:
                if delay==.4:raise
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)

def main(recovery_dir=None):
    recovery_dir=Path(recovery_dir or settings_root()/'Recovery')
    recovery=None
    def snapshot_path():
        return recovery_dir/('Sequence-'+uuid.uuid4().hex+'.json')
    def backup():
        nonlocal recovery
        try:
            recovery_dir.mkdir(parents=True,exist_ok=True)
            if recovery is None:
                recovery=snapshot_path()
            write_project(recovery,document())
        except OSError as exc:
            mb.showwarning('Recovery unavailable','Save a project copy manually. '+str(exc))

    root=t.Tk()
    controls.install(root)
    root.iconphoto(True,t.PhotoImage(file=str(helpguide.MEDIA/'brand.png')))
    root.title('ReelChisel '+helpguide.VERSION+'   /   Windows')
    root.geometry('1320x750')
    root.configure(bg='#101214')
    root.option_add('*Font','{Segoe UI} 11')
    rows=[]
    voices=[]
    layers=[]
    def state():
        return deepcopy([rows,voices,layers])
    def document():
        if any(c.get("look") for c in rows+layers):return dict(format=13,clips=rows,narration=voices,layers=layers)
        if any("transforms" in c for c in rows+layers):return dict(format=12,clips=rows,narration=voices,layers=layers)
        if layers or any(tracks.image(c["path"]) for c in rows):return dict(format=11 if any(v["kind"]==captions.KIND for v in layers) else 10 if any(v["kind"]==titles.KIND for v in layers) else 9 if any(c.get(k) for c in layers for k in tracks.MIX_FLAGS) else 8 if any(v.get("binding") for v in layers) else 7 if any(v['kind']==tutorial.KIND for v in layers) else 6 if any(v["kind"]=="B-roll" for v in layers) else 4,clips=rows,narration=voices,layers=layers)
        advanced=any(v.get('anchor') for v in voices) or any(c.get('transition') for c in rows)
        return dict(format=3 if advanced else 2,clips=rows,narration=voices) if voices or advanced else rows
    events=queue.Queue()
    exports=0
    timers={}
    def cleanup(event):
        if event.widget is root:
            for timer in timers.values():
                root.after_cancel(timer)
            timers.clear()
    root.bind('<Destroy>',cleanup,add='+')
    status=t.StringVar(value='Drag to scrub. Shift-drag to reorder clips. Click Apply after changing trim or volume.')
    def error(kind,e,tb):
        mb.showerror('ReelChisel',getattr(e,'output',str(e)),parent=root.grab_current() or root)
    root.report_callback_exception=error
    def bar():
        f=t.Frame(root,bg='#101214')
        f.pack(fill='x',padx=14,pady=4)
        return f
    root.minsize(960,680)
    shelf=media_shelf.Shelf(root,status)
    root.shelf=shelf
    top=bar()
    from PIL import Image,ImageTk
    with Image.open(helpguide.MEDIA/'brand.png') as logo:
        root.brand=ImageTk.PhotoImage(logo.resize((26,26),Image.Resampling.LANCZOS))
    t.Label(top,image=root.brand,text=' ReelChisel',compound='left',font=('Segoe UI Semibold',12),
            bg='#101214',fg='#f6f7f2').pack(side='left',padx=5)
    stage=t.Frame(root,bg='#1c2126',height=282)
    stage.pack(fill='x',padx=16)
    stage.pack_propagate(False)
    tools=t.Frame(root,bg='#1c2126')
    tools.pack(in_=stage,side='right',fill='y')
    t.Label(tools,text='Editing tools',bg='#1c2126',fg='white').pack(pady=4)
    monitor=t.Label(root,bg='#15181b',fg='white',text='Add a clip to the timeline to preview it')
    monitor.pack(in_=stage,fill='both',expand=True)
    frames=queue.Queue()
    pending=[None]
    busy=[False]
    generation=[0]
    def request_frame():
        generation[0]+=1
        pending[0]=None
        if not rows or not box.curselection():
            monitor.configure(image='',text='Add a clip to the timeline to preview it')
            return
        c=rows[box.curselection()[0]]
        try:
            position=float(values[3].get())
        except ValueError:
            return
        if c['start']<=position<c['end']:
            units=max(12,min(64,(monitor.winfo_height()-4)//9,(monitor.winfo_width()-4)//16))
            at=sum(r['end']-r['start'] for r in rows[:box.curselection()[0]])+position-c['start']
            active=[dict(v,elapsed=at-v['at']) for v in layers if v['kind'] in tracks.VISUAL+(tutorial.KIND,titles.KIND,captions.KIND) and v['at']<=at<v['at']+v['duration']]
            pending[0]=(generation[0],c.copy(),position,grade_filter(c),f'{16*units}:{9*units}',active)
    def frame_bytes(c,position,grade,size,active):
        with tempfile.TemporaryDirectory() as folder:
            still=tracks.image(c['path'])
            args=[] if still else ['-ss',str(position)]
            vf=grade+f',scale={size}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={size}:(ow-iw)/2:(oh-ih)/2,setsar=1'
            if still:vf+=tracks.motion(c,size,'30',1,(position-c['start'])/(c['end']-c['start']))
            vf+=mk.picture(c,size,30,100*(position-c["start"])/(c["end"]-c["start"]))
            vf+=looks.filters(c,30,position-c["start"])
            extra,graph,video=tracks.composite('[base]',tracks.visuals(active),size,1,True)
            more,video=titles.graph(video,active,folder,instant=True)
            graph.extend(more)
            more,video=captions.graph(video,active,folder,instant=True)
            graph.extend(more)
            more,video=tutorial.graph(video,[v for v in active if v['kind']==tutorial.KIND],folder,instant=True)
            graph.extend(more)
            data=run(['ffmpeg','-v','error',*args,'-i',c['path'],*extra,'-filter_complex',';'.join(['[0:v:0]'+vf+'[base]']+graph),'-map',video,'-frames:v','1','-threads','1','-f','image2pipe','-c:v','png','pipe:1'])
            return data
    def decode(token,c,position,grade,size,active):
        try:data=frame_bytes(c,position,grade,size,active)
        except (ValueError,OSError,sp.CalledProcessError):
            data=None
        frames.put((token,data))
    def pump():
        timers['frames']=root.after(35,pump)
        if not frames.empty():
            token,data=frames.get()
            busy[0]=False
            if token==generation[0]:
                if data:
                    monitor.frame=t.PhotoImage(data=data,format='png')
                    monitor.configure(image=monitor.frame,text='')
                else:
                    monitor.configure(image='',text='No frame here. Try a slightly earlier position.')
        if pending[0] and not busy[0]:
            busy[0]=True
            threading.Thread(target=decode,args=pending[0],daemon=True).start()
            pending[0]=None
    pump()
    box=t.Listbox(root,height=3,bg='#252a30',fg='white',selectbackground='#456117',exportselection=False)
    box.pack(fill='both',expand=True,padx=16)
    timeline=t.Canvas(root,cursor='hand2',height=70,bg='#15181b',highlightthickness=0)
    clock=t.Frame(root,height=52,bg='#101214')
    readout=t.Label(clock,anchor='e',bg='#101214',fg='#f6f7f2')
    readout.place(relx=1,anchor='ne')
    clock.pack(fill='x',padx=16)
    timeline.pack(fill='x',padx=16)
    ruler=t.Canvas(clock,bg='#101214',highlightthickness=0,height=22)
    ruler.place(x=0,rely=1,anchor='sw',relwidth=1,height=17)
    zoom=1
    origin=0.
    def span():return max(1,timeline.winfo_width())*zoom
    def align():
        nonlocal origin
        origin=max(0,min(origin,1-1/zoom))
        for canvas in (timeline,ruler,lane):
            canvas.configure(scrollregion=(0,0,span(),canvas.winfo_height()))
            canvas.xview_moveto(origin)
        if bands is not None:
            bands.zoom=zoom
            bands.origin=origin
            bands.canvas.xview_moveto(origin)
        scroll.set(origin,origin+1/zoom)
    def pan(op,value,*units):
        nonlocal origin
        origin=float(value) if op=='moveto' else origin+int(value)*(.85 if units[0]=='pages' else .08)/zoom
        align()
        bands.draw()
    def magnify(factor):
        nonlocal zoom,origin
        try:center=position()/(tracks.length(rows) or 1)
        except (ValueError,IndexError,t.TclError):center=origin+.5/zoom
        zoom=min(16,max(1,int(zoom*factor)))
        origin=center-.5/zoom
        fit.configure(text=f'{zoom}×  Fit')
        align()
        draw()
        draw_voice()
        bands.draw()
    from tkinter import ttk
    for x,title,factor in [(142,'−',.5),(192,'+',2)]:
        ttk.Button(clock,padding=0,text=title,command=lambda f=factor:magnify(f)).place(x=x,y=0,width=48,height=34)
    fit=ttk.Button(clock,padding=0,text='1×  Fit',command=lambda:magnify(0))
    fit.place(x=242,y=0,width=92,height=34)
    scroll=ttk.Scrollbar(clock,orient='horizontal',command=pan)
    scroll.place(x=345,y=6,relwidth=1,width=-505)
    def ticks(*_):
        ruler.delete('all')
        total=tracks.length(rows)
        width=span()
        if not total or width<60:return
        step=next((n*10**k for k in range(-3,10) for n in (1,2,5) if n*10**k*width/total>=85),total)
        for j in range(int(total/step)+1):
            sec=j*step
            x=sec*width/total
            ruler.create_line(x,6,x,21,fill='#7295ae')
            if x+63<width:ruler.create_text(x+5,11,anchor='w',text=f'{sec:g}s',fill='#bdd4e6')
    ruler.bind('<Configure>',ticks)
    bands=None
    saved=state()
    future=[]
    history=[]
    previous=state()
    label_font=controls.font.nametofont('TkDefaultFont')
    def draw(*_):
        align()
        ticks()
        timeline.delete('all')
        total=sum(c['end']-c['start'] for c in rows)
        x=0
        shelf.sequence=[Path(c['path']) for c in rows]
        if not rows:
            width=timeline.winfo_width()
            timeline.create_rectangle(5,5,width-6,63,outline='#53758b',dash=(6,4),fill='#171a1e')
            timeline.create_text(width/2,34,fill='#c4dce9',font=('Segoe UI Semibold',11),text='＋   Drag video or images here to start your timeline')
        for i,c in enumerate(rows):
            w=span()*(c['end']-c['start'])/total
            timeline.create_rectangle(x,5,x+w,62,fill='#496313' if i in box.curselection() else '#39444d')
            available=w-14
            thumb=shelf.images.get(Path(c['path']))
            if thumb and w>220:
                timeline.create_image(x+w-3,34,anchor='e',image=thumb)
                available-=thumb.width()+6
            number=str(i+1)
            timing=f"{number}   {c['end']-c['start']:.2f}s"
            name=Path(c['path']).name
            if label_font.measure(timing)>available:timing=number
            if label_font.measure(timing)<=available:
                timeline.create_text(x+6,20,anchor='w',fill='white',text=timing,font=label_font)
                if label_font.measure(name)>available:
                    while name and label_font.measure(name+'…')>available:name=name[:-1]
                    name=name+'…' if name else ''
                if name:timeline.create_text(x+6,47,anchor='w',fill='white',text=name,font=label_font)
            if tracks.image(c['path']):timeline.create_line(x+w-3,9,x+w-3,59,width=4,fill='#f5cc73')
            mk.diamonds(timeline,c,x,w,55)
            for mark in c.get('highlights',[]):
                if c['start']<=mark<c['end']:
                    mx=x+w*(mark-c['start'])/(c['end']-c['start'])
                    timeline.create_polygon(mx-5,9,mx+5,9,mx,19,fill='#48f6ef',tags='highlight')
            x+=w
        cursor()
    def cursor():
        if bands is not None:bands.marker()
        timeline.delete('cursor')
        readout.configure(text='0.00 / 0.00 s')
        if not rows or not box.curselection():return
        i=index()
        try:point=float(values[3].get())
        except ValueError:return
        if not rows[i]['start']<=point<=rows[i]['end']:return
        elapsed=sum(c['end']-c['start'] for c in rows[:i])+point-rows[i]['start']
        total=sum(c['end']-c['start'] for c in rows)
        width=span()
        x=width*elapsed/total
        timeline.create_line(x,0,x,70,fill='#d6ff54',width=5,tags='cursor')
        grip=max(10,min(width-10,x))
        timeline.create_oval(grip-9,25,grip+9,45,fill='#d6ff54',outline='#1c2126',width=2,tags='cursor')
        for dx in (-2,2):
            timeline.create_line(grip+dx,31,grip+dx,39,fill='#1c2126',tags='cursor')
        warning='Voice exceeds video     ' if any(v['at']+v['duration']>total for v in voices) else ''
        if any(c.get('solo') for c in layers):
            readout.configure(text=f'SOLO   {elapsed:.2f}s',fg='#d6ff54')
            return
        readout.configure(fg='#f6f7f2')
        readout.configure(text=f'{warning if clock.winfo_width()>850 else (chr(9888) if warning else str())}{elapsed:.2f} / {total:.2f} s')
    drag=[None]
    def target(x):
        remaining=max(0,timeline.canvasx(x))/span()*sum(c['end']-c['start'] for c in rows)
        for i,c in enumerate(rows):
            remaining-=c['end']-c['start']
            if remaining<0:return i
        return len(rows)-1
    resizing=[None]
    def edge(x):
        for i,c in enumerate(rows):
            if tracks.image(c['path']) and abs(boundary(None,i+1)-timeline.canvasx(x))<=7:return i
    def start_seek(e):
        i=edge(e.x)
        if i is None:return seek(e)
        resizing[0]=(i,e.x,tracks.length(rows)/span(),rows[i]['end'])
    def begin_move(e):
        if rows:drag[0]=target(e.x)
    def moving(e):
        if drag[0] is not None:
            status.set(f'Move clip {drag[0]+1} to position {target(e.x)+1}. Release to apply.')
    def finish_move(e):
        if resizing[0]:
            i,x,scale,end=resizing[0];resizing[0]=None
            rows[i]['end']=min(rows[i]['start']+86400,max(rows[i]['start']+.1,end+(e.x-x)*scale))
            refresh(i);return
        source=drag[0]
        drag[0]=None
        if source is None or source>=len(rows):return
        dest=target(e.x)
        if source!=dest:
            rows.insert(dest,rows.pop(source))
            refresh(dest)
        status.set('Shift-drag to reorder clips. Ctrl+Z undoes the move.')
    timeline.bind('<Shift-Button-1>',begin_move)
    timeline.bind('<ButtonRelease-1>',finish_move)
    def seek(e):
        if resizing[0]:
            i,x,scale,end=resizing[0]
            status.set(f"Photo duration {max(.1,end-rows[i]['start']+(e.x-x)*scale):.2f} s · release to apply")
            return
        if drag[0] is not None:
            moving(e)
            return
        offset=min(0.999999,max(0,timeline.canvasx(e.x))/span())*sum(c['end']-c['start'] for c in rows)
        for i,c in enumerate(rows):
            length=c['end']-c['start']
            if offset<length:
                box.selection_clear(0,'end')
                box.selection_set(i)
                box.see(i)
                if getattr(timeline,'last_clip',None)!=i or getattr(e,'num',None)==1:
                    select()
                timeline.last_clip=i
                values[3].set(c['start']+offset)

                return
            offset-=length
    def ruler_seek(e):
        from types import SimpleNamespace
        seek(SimpleNamespace(x=e.x*timeline.winfo_width()/max(1,ruler.winfo_width()),num=1))
    ruler.configure(cursor='hand2')
    ruler.bind('<Button-1>',ruler_seek)
    ruler.bind('<B1-Motion>',ruler_seek)
    timeline.bind('<Configure>',draw)
    timeline.bind('<Button-1>',start_seek)
    timeline.bind('<Motion>',lambda e:timeline.configure(cursor='sb_h_double_arrow' if edge(e.x) is not None else 'hand2'))
    timeline.bind('<B1-Motion>',seek)
    def play():
        c=rows[index()]
        start=float(values[3].get())
        if not c['start']<=start<c['end']:start=c['start']
        if tracks.image(c['path']):return sequence()
        sp.Popen(['ffplay','-autoexit','-ss',str(start),'-t',str(c['end']-start),'-vf',grade_filter(c),'-af','volume='+str(c['volume']),c['path']],creationflags=sp.CREATE_NO_WINDOW)
    def restore(source,target):
        if source:
            target.append(previous.copy())
            rows[:],voices[:],layers[:]=deepcopy(source.pop())
            previous[:]=state()
            refresh()
    def fade_dialog():
        i=index()
        dialog=t.Toplevel(root)
        dialog.title('Fade through black')
        dialog.transient(root)
        helpguide.modal_help(dialog)
        entries={}
        for key,label in [('fade_in','Fade in (seconds)'),('fade_out','Fade out (seconds)')]:
            t.Label(dialog,text=label).pack()
            entries[key]=t.Entry(dialog)
            entries[key].insert(0,str(rows[i].get(key,0)))
            entries[key].pack()
        t.Label(dialog,text='Picture and sound fade together. Use zero to disable.\nChoose Render preview to see the result.').pack(padx=14,pady=10)
        def commit():
            updated=dict(rows[i],**{k:float(v.get()) for k,v in entries.items()})
            fades(updated)
            rows[i]=updated
            dialog.destroy()
            refresh(i)
        button(dialog,'Apply fades',commit)
        button(dialog,'Cancel',dialog.destroy)
        dialog.grab_set()
    def grade():
        i=index()
        dialog=t.Toplevel(root)
        dialog.title('Clip colour')
        dialog.transient(root)
        helpguide.modal_help(dialog)
        sliders={}
        for name,low,high,default in GRADE:
            control=t.Scale(dialog,label=name,from_=low,to=high,resolution=.01,length=360,orient='horizontal')
            control.set(rows[i].get('grade',{}).get(name,default))
            control.pack()
            sliders[name]=control
        def commit(reset=False):
            updated=rows[i].copy()
            if reset:
                updated.pop('grade',None)
            else:
                updated['grade']={name:slider.get() for name,slider in sliders.items()}
            rows[i]=updated
            dialog.destroy()
            refresh(i)
        button(dialog,'Apply colour',commit)
        button(dialog,'Reset colour',lambda:commit(True))
        button(dialog,'Cancel',dialog.destroy)
        dialog.grab_set()
    def undo(*_):
        restore(history,future)
    def redo(*_):
        restore(future,history)
    root.bind('<Control-z>',undo)
    root.bind('<Control-y>',redo)
    lane=t.Canvas(root,height=28,bg='#15181b',highlightthickness=0,cursor='hand2')
    def draw_voice(*_):
        align()
        lane.delete('all')
        if not voices:
            lane.pack_forget()
            return
        if not lane.winfo_manager():lane.pack(before=fields,fill='x',padx=16)
        total=sum(c['end']-c['start'] for c in rows)
        if not total:return
        scale=span()/total
        # Group overlapping takes into one labelled span without changing the mix.
        spans=[]
        for n,c in sorted(enumerate(voices,1),key=lambda pair:pair[1]['at']):
            x=c['at']*scale
            end=min(span(),x+c['duration']*scale)
            if spans and x<spans[-1][1]:
                spans[-1][1]=max(spans[-1][1],end)
                spans[-1][3]+=1
            else:spans.append([x,end,n,1])
        for x,end,n,count in spans:
            if end<=x:continue
            lane.create_rectangle(x,2,end,26,fill='#8058a2',outline='#dfc7ef')
            title=f'Voice {n}' if count==1 else f'{count} voices'
            if end-x>label_font.measure(title)+12:
                lane.create_text(x+6,14,anchor='w',fill='white',text=title,font=label_font)
    lane.bind('<Configure>',draw_voice)
    fields=bar()
    values=[]
    for label in ['In (s)','Out (s)','Volume (1 = original)','Split at source second']:
        t.Label(fields,text=label,bg='#101214',fg='white').pack(side='left')
        v=t.StringVar()
        values.append(v)
        t.Entry(fields,textvariable=v,width=10,bg='#24292e',fg='white',insertbackground='white',relief='flat',highlightthickness=1,highlightbackground='#435367',highlightcolor='#d6ff54').pack(side='left',padx=4)
    values[3].trace_add('write',lambda *_:(request_frame(),cursor()))
    bottom=bar()
    message=t.Label(root,textvariable=status,bg='#101214',fg='#d6ff54',anchor='w',height=1)
    message.pack(fill='x',padx=16,pady=2)
    root.hint_bar=(message,status)
    def index():
        if not box.curselection(): raise ValueError('Select a clip first')
        return box.curselection()[0]
    def select(*_):
        draw()
        if box.curselection():
            c=rows[index()]
            for v,n in zip(values,[c['start'],c['end'],c['volume'],(c['start']+c['end'])/2]): v.set(n)
    box.bind('<<ListboxSelect>>',select)
    def refresh(i=0):
        scenes.identify(rows)
        word_timing.identify(voices)
        issues=scenes.sync(rows,voices)+word_timing.sync(layers,voices)
        if issues:status.set(issues[0])
        draw_voice()
        bands.draw()
        backup()
        if previous!=state():
            future.clear()
            history.append(previous.copy())
            del history[:-100]
            previous[:]=state()
        draw()
        box.delete(0,'end')
        request_frame()
        for j,c in enumerate(rows):
            effect=c.get('transition')
            suffix='    → '+transitions.LABEL[effect['effect']] if effect and j+1<len(rows) else ''
            box.insert('end',f"  {j+1:02}     {Path(c['path']).name}       {c['start']:.3f} - {c['end']:.3f} s      volume {c['volume']}{suffix}")
        if rows:
            i=min(i,len(rows)-1)
            box.selection_set(i)
            box.see(i)
            select()
    def practice():
        samples=[clip(str(helpguide.MEDIA/name)) for name in ('Evening.mp4','Morning.mp4')]
        first=len(rows)
        rows.extend(samples)
        refresh(first)
        status.set('Practice clips added. Follow Your first edit in Help.')
    def add():
        insert_media(list(map(Path,fd.askopenfilenames())),None)
    def insert_media(paths,i,at=None):
        if not paths:return
        clips=[];sounds=[]
        start=position() if at is None else at
        for path in paths:
            if tracks.sound(path):
                sounds.append(tracks.make(path,'Music',start))
                start+=sounds[-1]['duration']
            else:
                item=clip(str(path.absolute()))
                if item['end']<=0:raise ValueError('Empty recording')
                clips.append(item)
        if i is None:i=len(rows)
        rows[i:i]=clips
        layers.extend(sounds)
        refresh(i if clips else selected())
        status.set(f'Added {len(clips)} picture clips and {len(sounds)} music items. Use Tracks for timing, effects and overlays.')
    def boundary(x,i=None):
        edges=[0]
        for c in rows:edges.append(edges[-1]+c['end']-c['start'])
        width=span()
        pixels=[max(2,min(width-2,width*v/(edges[-1] or 1))) for v in edges]
        return pixels[i] if i is not None else min(range(len(edges)),key=lambda j:abs(pixels[j]-timeline.canvasx(x)))
    shelf.connect(timeline,box,insert_media,boundary)
    def project(save,recover=False):
        nonlocal recovery
        if save:
            p=fd.asksaveasfilename(defaultextension='.json',filetypes=[('Windows project','*.json')])
            if p:
                if Path(p).suffix.lower()!='.json': raise ValueError('Use .json')
                write_project(Path(p),document())
                saved[:]=state()
                status.set('Saved '+p)
                return True
        else:
            options={}
            if recover:
                recovery_dir.mkdir(parents=True,exist_ok=True)
                options=dict(initialdir=str(recovery_dir),title='Recover a sequence (sort by Date modified)')
            p=fd.askopenfilename(**options,filetypes=[('Windows project','*.json')])
            if p:
                data=json.loads(Path(p).read_text())
                extra=[]
                audio=[]
                if isinstance(data,dict):
                    if data.get('format') not in (2,3,4,5,6,7,8,9,10,11,12,13):raise ValueError('Unsupported project version')
                    extra=data.get('layers',[])
                    audio=data['narration']
                    data=data['clips']
                if not isinstance(data,list): raise ValueError('Expected a clip list')
                scenes.identify(data)
                word_timing.identify(audio)
                original=deepcopy([data,audio,extra])
                loaded=tracks.load(extra,Path(p).parent)
                if loaded is None:return
                linked=narration.load(audio,Path(p).parent)
                if linked is None:return
                sources={}
                for c in data:
                    if c.get("transition"):transitions.spec(**c["transition"])
                    looks.validate(c.get("look",{}))
                    mk.check(c)
                    grade_filter(c)
                    fades(c)
                    old=c['path']
                    if old not in sources:
                        path=Path(old)
                        if not path.is_absolute():
                            path=Path(p).parent/path
                        if not path.is_file():
                            replacement=fd.askopenfilename(
                                title=f'Locate missing video: {path.name}',
                                initialdir=str(Path(p).parent))
                            if not replacement:return
                            path=Path(replacement)
                        sources[old]=clip(str(path.resolve()))
                    media=sources[old]
                    if tracks.image(media['path']):tracks.photo(c)
                    elif not 0<=c['start']<c['end']<=media['end']:
                        raise ValueError(f"{media['path']} cannot cover the saved cut through {c['end']} seconds")
                    if not 0<=c['volume']<=10:raise ValueError('Invalid project volume')
                    c.update(path=media['path'],audio=media['audio'])
                if not can_leave():return
                recovery=None
                layers[:]=loaded
                voices[:]=linked
                rows[:]=data
                saved[:]=original
                refresh()
                history.clear()
                future.clear()
                status.set('Media links updated. Use Save as to keep them.' if state()!=saved else 'Opened '+p)
    def can_leave():
        if state()==saved:return True
        answer=mb.askyesnocancel('Unsaved edits','Save the current sequence before continuing?')
        if answer is None:return False
        return not answer or project(True)
    def edit(action):
        i=index()
        c=rows[i]
        if isinstance(action,int):
            j=max(0,min(len(rows)-1,i+action))
            rows.insert(j,rows.pop(i))
            i=j
        elif action=='Remove': rows.pop(i)
        elif action=='Duplicate': rows.insert(i,c.copy())
        else:
            a,b,g=map(lambda v:float(v.get()),values[:3])
            if not 0<=a<b<=(a+86400 if tracks.image(c['path']) else clip(c['path'])['end']) or not 0<=g<=10: raise ValueError('Check source times and volume (0 to 10)')
            new=dict(c,start=a,end=b,volume=g)
            if action=='Split':
                s=float(values[3].get())
                if not a<s<b: raise ValueError('Split inside the clip')
                rows[i:i+1]=scenes.split(new,s,voices)
            else: rows[i]=new
        refresh(i)
    playback=queue.Queue()
    cache={}
    player=[None]
    building=[False]
    def launch_sequence(path,offset):
        if player[0] and player[0].poll() is None:
            player[0].terminate()
        player[0]=sp.Popen(['ffplay','-autoexit','-ss',str(offset),'-window_title','ReelChisel sequence',path],
                           creationflags=sp.CREATE_NO_WINDOW)
        status.set('Playing sequence in a separate window. Space pauses. Esc closes.')
    def sequence():
        if not rows or building[0]:return
        i=index()
        point=float(values[3].get())
        if not rows[i]['start']<=point<rows[i]['end']:
            raise ValueError('Choose a point inside the selected clip')
        offset=sum(c['end']-c['start'] for c in rows[:i])+point-rows[i]['start']
        snapshot,spoken,extra=state()
        rate=fps.get()
        key=(json.dumps([snapshot,spoken,extra],sort_keys=True),rate,tuple(Path(c['path']).stat().st_mtime_ns for c in snapshot+spoken+extra))
        if key in cache and Path(cache[key]).exists():
            launch_sequence(cache[key],offset)
            return
        path=str(Path(tempfile.mkdtemp(dir=WORKSPACE))/'sequence.mp4')
        building[0]=True
        status.set('Preparing 720p sequence playback. Subsequent seeks reuse this render.')
        def work():
            try:
                render(snapshot,path,'1280:720',rate,'Balanced',spoken,extra)
                playback.put((key,path,offset,None))
            except Exception as exc:
                playback.put((key,path,offset,str(exc)))
        threading.Thread(target=work).start()
    def export(preview):
        nonlocal exports
        if not rows:return
        p=str(Path(tempfile.mkdtemp(dir=WORKSPACE))/'preview.mp4') if preview else fd.asksaveasfilename(defaultextension='.mp4')
        if not p:return
        if Path(p).exists() or Path(p).suffix.lower()!='.mp4':raise ValueError('Choose a new MP4 filename')
        snapshot,spoken,extra=state()
        status.set('Rendering applied edits. Keep ReelChisel open.')
        size=resolution.get()
        rate=fps.get()
        preset=quality.get()
        def work():
            try:
                render(snapshot,p,size,rate,preset,spoken,extra)
                events.put((p,preview))
            except Exception as e:events.put((str(getattr(e,'output',e)),False))
        threading.Thread(target=work).start()
        exports+=1
    def poll():
        nonlocal exports
        timers['events']=root.after(200,poll)
        while not playback.empty():
            key,path,offset,error=playback.get()
            building[0]=False
            if error:
                status.set(error)
            else:
                cache[key]=path
                launch_sequence(path,offset)
        while not events.empty():
            msg,play=events.get()
            exports-=1
            status.set(msg)
            if play:os.startfile(msg)
    def button(f,label,fn):
        control=t.Button(f,text=label,command=fn,bg='#ddedea',relief='flat')
        control.action_icon=label in action_icons.paths
        if f is tools:control.tool_tile=True
        if f is tools:control.pack(fill='x',padx=8,pady=2)
        else:control.pack(side='left',padx=4)
        guide.hint(control,label)
    guide=helpguide.Guide(root,practice)
    for w in (*shelf.panel.winfo_children(),*shelf.options.winfo_children(),*shelf.tabs.winfo_children()):
        if isinstance(w,(t.Button,t.Entry)):guide.hint(w,'Add B-roll' if w is shelf.broll else 'Add image overlay' if w is shelf.overlay else 'Record…' if isinstance(w,t.Button) and w.cget('text')=='Record…' else 'Import media')
    guide.hint(shelf.importer,'Import media')
    guide.hint(shelf.record,'Record…')
    guide.hint(shelf.tree,'Import media')
    guide.hint(box,'Clips')
    guide.hint(timeline,'Timeline')
    for label,entry in zip(*[iter(fields.winfo_children())]*2):
        guide.hint(entry,label.cget('text'))
    resolution=t.StringVar(value='1920:1080')
    button(bottom,'Undo',undo)
    button(bottom,'Redo',redo)
    button(bottom,'Play clip',play)
    button(bottom,'Play sequence',sequence)
    def close():
        if getattr(root,'recorder',None) and root.recorder.winfo_exists():
            root.recorder.lift()
            mb.showinfo('Recorder','Close the recorder before leaving ReelChisel.')
            return
        if root.grab_current():
            root.grab_current().lift()
            return
        if studio.window and studio.window.winfo_exists():
            studio.window.lift()
            return
        if exports or building[0]:
            mb.showinfo('Render in progress','Wait for the current render to finish before closing ReelChisel.')
            return
        if can_leave():root.destroy()
    root.protocol('WM_DELETE_WINDOW',close)
    def position():
        if not box.curselection():return 0
        i=index()
        return sum(c['end']-c['start'] for c in rows[:i])+max(0,float(values[3].get())-rows[i]['start'])
    def refresh_voice(at=None):
        if at is None:
            at=position() if box.curselection() else 0
        for i,c in enumerate(rows):
            length=c['end']-c['start']
            if at<length:
                refresh(i)
                values[3].set(c['start']+at)
                return
            at-=length
        refresh()
    studio=narration.Studio(root,rows,voices,refresh_voice,position,helpguide.PAGES['Narration Studio'])
    lane.bind('<Button-1>',lambda _:studio.open())
    guide.hint(lane,'Narration')
    agents=agents_ui.Agents(root,rows,refresh,status)
    agents.voices=voices
    agents.layers=layers
    agents.shelf=shelf
    def rough_cut():
        import roughcut_ui
        if not rows:return mb.showinfo('Rough cut','Add recordings to the timeline first.')
        roughcut_ui.show(agents)
    shelf.rough.configure(command=rough_cut)
    guide.hint(shelf.rough,'Rough cut…')
    agents.clip=clip
    shelf.duration=lambda:tracks.length(rows)
    def selected():return index() if box.curselection() else 0
    def refresh_tracks(i):
        if i==selected():refresh_voice()
        else:refresh(i)
    def edit_cue(i=None):
        total=sum(c['end']-c['start'] for c in rows)
        if total<.1:raise ValueError('Add a clip first.')
        d=min(total,2.)
        initial=layers[i] if i is not None else tutorial.make(min(position(),total-d),duration=d,travel=d*.3,click_at=d*.45)
        def frame(at,cue):
            active=[dict(v,elapsed=at-v['at']) for v in layers if v["kind"] in tracks.VISUAL+(titles.KIND,captions.KIND) and v['at']<=at<v['at']+v['duration']]
            if cue:active.append(dict(cue,elapsed=at-cue['at']))
            for clip in rows:
                length=clip['end']-clip['start']
                if at<length:return frame_bytes(clip,clip['start']+at,grade_filter(clip),'576:324',active)
                at-=length
            raise ValueError('Move the pointer inside the movie.')
        takes=deepcopy(voices)
        def commit(c):
            issues=word_timing.sync([c],takes)
            if issues:raise ValueError(issues[0])
            if c['at']+c['duration']>total+.00001:raise ValueError('End the cue inside the movie.')
            for j,v in enumerate(layers):
                if j!=i and v['kind']==tutorial.KIND and min(c['zoom'],v['zoom'])>1 and max(c['at'],v['at'])<min(c['at']+c['duration'],v['at']+v['duration']):raise ValueError('Separate overlapping zooms.')
            voices[:]=takes
            if i is None:layers.append(c)
            else:layers[i]=c
            refresh_voice(c['at'])
        tutorial.dialog(root,initial,frame,takes,commit,helpguide.PAGES['Tutorial pointers'])
    def edit_title(i=None):
        total=tracks.length(rows)
        if total<.1:raise ValueError('Add a picture or video first.')
        start=min(position(),total-.1)
        initial=layers[i] if i is not None else titles.make(start,min(4,max(.1,total-start)),'Your title',titles.PRESETS['Opening zoom'][3],size=106)
        def frame(at,title):
            stack=list(layers)
            if i is None:stack.append(title)
            else:stack[i]=title
            active=[dict(v,elapsed=at-v['at']) for v in stack if v['at']<=at<v['at']+v['duration']]
            for clip in rows:
                length=clip['end']-clip['start']
                if at<length:return frame_bytes(clip,clip['start']+at,grade_filter(clip),'448:252',active)
                at-=length
            raise ValueError('This key falls outside the movie. Shorten the title or extend the movie.')
        def commit(c):
            if c['at']>=total:raise ValueError('Start the title inside the movie.')
            if i is None:layers.append(c)
            else:layers[i]=c
            refresh_voice(min(total-.001,c['at']+c['duration']/2))
        titles.dialog(root,initial,frame,commit,helpguide.PAGES['Animated titles'])
    def edit_captions(i=None):
        total=tracks.length(rows)
        if total<.1:raise ValueError('Add a picture or video first.')
        other=[v for v in layers if v['kind']!=captions.KIND]
        def frame(at,c):
            active=[dict(v,elapsed=at-v['at']) for v in other+[c] if v['at']<=at<v['at']+v['duration']]
            for clip in rows:
                length=clip['end']-clip['start']
                if at<length:return frame_bytes(clip,clip['start']+at,grade_filter(clip),'384:216',active)
                at-=length
            raise ValueError('Preview time is outside the movie.')
        def commit(draft,n):
            layers[:]=other+draft
            refresh_voice(min(total-.001,draft[n]['at'] if draft else position()))
        captions.dialog(root,rows,voices,layers,position(),selected(),i,commit,frame,helpguide.PAGES['Captions'])
    def edit_tracks(initial=None):
        if initial is not None and layers[initial]['kind']==captions.KIND:return edit_captions(initial)
        if initial is not None and layers[initial]['kind']==titles.KIND:return edit_title(initial)
        if initial is not None and layers[initial]['kind']==tutorial.KIND:return edit_cue(initial)
        tracks.dialog(root,rows,layers,selected,refresh_tracks,position,initial,edit_tracks)
        window=root.grab_current()
        if window:
            def track_help(_):
                mb.showinfo('B-roll cutaways',helpguide.PAGES['B-roll cutaways'],parent=window)
                return 'break'
            window.bind('<F1>',track_help)
    bands=tracks.Bands(root,rows,layers,fields,refresh_tracks,selected,edit_tracks,status)
    bands.point=position
    t.Checkbutton(clock,text="Snap layers",variable=bands.snap,bg="#101214",fg="white",selectcolor="#496313").pack(side="left",anchor="n")
    clock.pack_propagate(False)

    def edit_motion(layer=None,cinema=False):
        if not rows:raise ValueError('Add a picture or video first.')
        targets=[(f'Picture {i+1} · {Path(c["path"]).name}',c,start,length) for i,c,start,length in scenes.layout(rows)]
        targets.extend((f'{c["kind"]} {i+1} · {Path(c["path"]).name}',c,c['at'],c['duration'])
                       for i,c in enumerate(layers) if c['kind'] in tracks.VISUAL and not c.get('locked') and (not cinema or c['kind']=='B-roll'))
        def geometry(c):
            if 'kind' not in c:return 50,50,512,288
            width=512*c['width']/100
            ratio=16/9
            if c.get('framing')!=tracks.FRAMING[0]:
                info=json.loads(run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height','-of','json',c['path']]))['streams'][0]
                ratio=info['width']/info['height']
            width=min(width,288*ratio);height=width/ratio
            return (50+(c['x']-50)*(1-width/512),50+(c['y']-50)*(1-height/288),width,height)
        def changed(drafts):
            result={}
            for i,data in drafts.items():
                original=targets[i][1]
                if cinema:
                    result[id(original)]=looks.apply(original,data)
                    continue
                result[id(original)]=dict({k:v for k,v in original.items() if k not in ('transforms','curve')},**data)
            return result
        def frame(drafts,i,t):
            _,_,start,length=targets[i]
            at=start+min(length*t/100,max(0,length-.05))
            edits=changed(drafts)
            active=[dict(edits.get(id(v),v),elapsed=at-v['at']) for v in layers if v['at']<=at<v['at']+v['duration']]
            for _,c,begin,d in scenes.layout(rows):
                if begin<=at<begin+d:
                    c=edits.get(id(c),c)
                    return frame_bytes(c,c['start']+at-begin,grade_filter(c),'512:288',active),at
            raise ValueError('This time is outside the movie.')
        def commit(drafts):
            edits=changed(drafts)
            rows[:]=[edits.get(id(c),c) for c in rows]
            layers[:]=[edits.get(id(c),c) for c in layers]
            refresh(selected())
        initial=selected() if layer is None else next(i for i,v in enumerate(targets) if v[1] is layers[layer])
        if cinema:return looks.dialog(root,targets,initial,frame,commit,helpguide.PAGES["Cinematic looks"])
        mk.dialog(root,targets,initial,geometry,frame,commit,helpguide.PAGES['Visual motion'])
    bands.motion=edit_motion
    bands.look=lambda i:edit_motion(i,True)
    button(tools,"Looks",lambda:edit_motion(cinema=True))
    button(tools,'Motion',edit_motion)
    button(tools,'Titles',edit_title)
    button(tools,'Captions',edit_captions)
    button(tools,'Tracks',edit_tracks)
    def overlay():
        paths=shelf.selected()
        if not paths or not all(tracks.image(p) for p in paths):raise ValueError('Select a library image first.')
        additions=[tracks.make(p,'Overlay',position()) for p in paths]
        layers.extend(additions);refresh_voice();edit_tracks(len(layers)-1)
    shelf.overlay.configure(command=overlay)
    def add_broll():
        if not rows:raise ValueError('Add a main picture clip first.')
        paths=shelf.selected()
        if not paths:raise ValueError('Select a video in My media first.')
        at=position();additions=[]
        for path in paths:
            item=tracks.make(path,'B-roll',at)
            additions.append(item);at+=item['duration']
        layers.extend(additions);refresh_voice();edit_tracks(len(layers)-len(additions))
    shelf.broll.configure(command=add_broll)
    guide.updates=updates.Checker(root,helpguide.VERSION,status)
    agents.studio=studio
    def scripts(proposal=None):
        scenes.dialog(root,rows,voices,refresh_voice,helpguide.PAGES['Scene scripts'],proposal)
    agents.scripts=scripts
    button(tools,'Scripts',scripts)
    button(tools,'Narration',studio.open)
    agents.guide=guide
    agent_button=t.Button(top,textvariable=agents.label,command=agents.panel,bg='#98e4d3',relief='flat')
    agent_button.pack(side='right',padx=2)
    guide.hint(agent_button,'Agents')
    button(top,'Tutorial',edit_cue)
    button(top,'Help',guide.open)
    button(top,'Import video',add)
    button(tools,'Colour',grade)
    button(tools,'Fades',fade_dialog)
    def preview_cut(i,effect):
        if building[0]:return
        a,b=deepcopy(rows[i:i+2])
        span=max(2.,(effect or {}).get('seconds',0))
        a['start']=max(a['start'],a['end']-span)
        b['end']=min(b['end'],b['start']+span)
        a['transition']=effect
        a['fade_in']=b['fade_out']=0
        path=str(Path(tempfile.mkdtemp(dir=WORKSPACE))/'transition.mp4')
        rate=fps.get()
        building[0]=True
        status.set('Preparing a short transition preview…')
        def work():
            try:
                render([a,b],path,'640:360',rate,'Balanced')
                playback.put(('transition',path,0,None))
            except Exception as exc:playback.put(('transition',path,0,str(exc)))
        threading.Thread(target=work).start()
    button(tools,'Transitions',lambda:transitions.dialog(root,rows,index(),refresh,helpguide.PAGES['Transitions'],preview_cut))
    button(top,'Open project',lambda:project(False))
    button(top,'Recover',lambda:project(False,True))
    button(top,'Save as',lambda:project(True))
    button(top,'Render preview',lambda:export(True))
    button(top,'Export MP4',lambda:export(False))
    fps=t.StringVar(value='30')
    quality=t.StringVar(value='High')
    def settings():
        dialog=t.Toplevel(root)
        dialog.title('Preview and export settings')
        dialog.transient(root)
        helpguide.modal_help(dialog)
        for label,var,options in [('Resolution',resolution,('1280:720','1920:1080','3840:2160')),
                                  ('Frames per second',fps,RATES),
                                  ('H.264 quality',quality,tuple(QUALITY))]:
            t.Label(dialog,text=label).pack(padx=36,pady=4)
            t.OptionMenu(dialog,var,*options).pack(fill='x',padx=24)
        t.Label(dialog,text='High preserves more detail. Compact saves space.\nChanges apply to the next render in this session.').pack(padx=18,pady=12)
        t.Button(dialog,text='Done',command=dialog.destroy).pack(pady=8)
        dialog.grab_set()
    button(top,'Export settings',settings)
    for label in ['Apply','Split','Duplicate','Remove','Up','Down']:
        button(bottom,label,lambda k=label:edit({'Up':-1,'Down':1}.get(k,k)))
    controls.wrap(top)
    controls.wrap(bottom)
    controls.wrap(fields,pairs=True)
    columns=[1]
    def resize_stage(event):
        if event.widget not in (root,top,bottom,fields,tools,lane,clock,message,bands.canvas):return
        reserved=sum(w.winfo_reqheight()+8 for w in (top,bottom,fields))
        reserved+=timeline.winfo_reqheight()+clock.winfo_reqheight()+message.winfo_reqheight()+10
        if lane.winfo_manager():reserved+=lane.winfo_reqheight()
        if bands.canvas.winfo_manager():reserved+=bands.canvas.winfo_reqheight()
        rows_height=box.winfo_reqheight()
        heading,*buttons=tools.winfo_children()
        tall=heading.winfo_reqheight()+8+sum(w.winfo_reqheight()+4 for w in buttons)
        count=2 if root.winfo_height()-reserved-rows_height<tall else 1
        if count!=columns[0]:
            columns[0]=count
            for w in (heading,*buttons):
                w.pack_forget()
                w.grid_forget()
            heading.grid(row=0,columnspan=count,pady=4)
            for j,w in enumerate(buttons):
                w.grid(row=1+j//count,column=j%count,sticky='ew',padx=4,pady=2)
        minimum=max(194,heading.winfo_reqheight()+8+sum(max(w.winfo_reqheight() for w in buttons[j:j+2])+4 for j in range(0,len(buttons),2)))
        root.minsize(960,max(680,reserved+minimum+rows_height))
        height=max(minimum,root.winfo_height()-reserved-rows_height)
        if int(stage['height'])!=height:stage.configure(height=height)
    root.bind('<Configure>',resize_stage,add='+')
    bands.canvas.bind('<Unmap>',resize_stage,add='+')
    lane.bind('<Unmap>',resize_stage,add='+')
    monitor.bind('<Configure>',lambda _:request_frame())
    shelf.redraw=draw
    draw()
    poll()
    root.mainloop()

if __name__=='__main__':main()
