"""Interactive local recorder. No agent endpoint can initiate capture."""
import ctypes, json, queue, threading, tkinter as tk
from ctypes import wintypes
from pathlib import Path
from tkinter import ttk, filedialog, messagebox
import recording as rec

def sources():
    import win32gui as gui
    result={}
    def add(h,_):
        title=gui.GetWindowText(h).strip()
        if title and gui.IsWindowVisible(h) and not gui.IsIconic(h):
            result[f'Window · {title[:85]} ({h})']=('hwnd',h)
    gui.EnumWindows(add,None)
    result['Display · primary screen (includes other apps)']=('monitor_idx',0)
    return result

def shortcuts(stop,events):
    u=ctypes.windll.user32
    ids=[]
    try:
        for i,key in enumerate((0x77,0x78,0x79),1):
            if u.RegisterHotKey(None,i,0x4000,key):ids.append(i)
            else:events.put(('warning',f'F{i+7} unavailable. Use the buttons.'))
        msg=wintypes.MSG()
        while not stop.wait(.04):
            while u.PeekMessageW(ctypes.byref(msg),None,0x312,0x312,1):
                events.put(('key',int(msg.wParam)))
    finally:
        for i in ids:u.UnregisterHotKey(None,i)

def open_recorder(shelf):
    root=shelf.panel.winfo_toplevel()
    old=getattr(root,'recorder',None)
    if old and old.winfo_exists():old.lift();return
    w=root.recorder=tk.Toplevel(root)
    w.title('Record · ReelChisel')
    w.configure(bg='#171923')
    w.resizable(True,False)
    events=queue.Queue()
    quit_keys=threading.Event()
    prefs=shelf.file.with_name('recording.json')
    try:folder=json.loads(prefs.read_text(encoding='utf8'))['folder']
    except (OSError,ValueError,KeyError):folder=str(Path.home()/'Videos'/'ReelChisel')
    target=tk.StringVar();dest=tk.StringVar(value=folder)
    cursor,system,mic,append=[tk.BooleanVar(value=v) for v in (True,False,False,False)]
    fps=tk.IntVar(value=30);quality=tk.StringVar(value='High')
    status=tk.StringVar(value='Choose a game window or display, then preview.')
    note=tk.StringVar()
    take=None;busy=False;armed=False;generation=0;choices={}
    def row():
        f=ttk.Frame(w,padding=3);f.pack(fill='x',padx=10);return f
    def btn(f,label,fn):
        b=ttk.Button(f,text=label,command=fn);b.pack(side='left',padx=2);return b
    f=row()
    pick=ttk.Combobox(f,textvariable=target,state='readonly',width=46)
    pick.pack(side='left',expand=True,fill='x')
    def refresh():
        nonlocal choices
        choices=sources();pick.configure(values=list(choices))
        if target.get() not in choices:target.set('')
    refresh()
    reload_btn=btn(f,'Refresh',refresh)
    def worker(kind,fn):
        def job():
            try:events.put((kind,fn()))
            except Exception as ex:events.put(('error',str(ex)))
        threading.Thread(target=job,daemon=True).start()
    def preview():
        nonlocal busy
        if target.get() not in choices:return
        busy=True;update()
        src,cur=choices[target.get()],cursor.get()
        settings=options().copy()
        worker('image',lambda:rec.preview(src,cur,settings['camera'],settings['corner'],settings['size']))
    preview_btn=btn(f,'Preview',preview)
    canvas=tk.Canvas(w,width=360,height=202,bg='#0b1020',highlightthickness=0)
    canvas.pack(pady=5)
    pick.bind('<<ComboboxSelected>>',lambda _:canvas.delete('all'))
    f=row()
    checks=[]
    for label,var in [('Cursor',cursor),('System audio',system),('Microphone',mic),('Add to timeline',append)]:
        c=ttk.Checkbutton(f,text=label,variable=var);c.pack(side='left',padx=4);checks.append(c)
    editable=tk.BooleanVar(value=False)
    separate=ttk.Checkbutton(row(),text='Also save Editable.json with separate tracks (uses extra disk and CPU)',variable=editable)
    separate.pack(anchor='w')
    checks.append(separate)
    camera=tk.StringVar(value='Off')
    corner=tk.StringVar(value='Bottom right')
    size=tk.IntVar(value=25)
    gains=[tk.IntVar(value=100) for _ in range(2)]
    def options():
        return dict(camera='' if camera.get()=='Off' else camera.get(),corner=corner.get(),
                    size=size.get(),system_gain=gains[0].get(),mic_gain=gains[1].get())
    f=row()
    def choice(parent,var,values,width):
        box=ttk.Combobox(parent,textvariable=var,values=values,width=width,state='readonly')
        box.pack(side='left',padx=3)
        box.bind('<<ComboboxSelected>>',lambda _:canvas.delete('all'))
        return box
    ttk.Label(f,text='Webcam').pack(side='left')
    cam=choice(f,camera,['Off'],21)
    scan=btn(f,'Find cameras',lambda:scan_devices())
    def scan_devices():
        nonlocal busy
        busy=True;update();worker('devices',rec.cameras)
    place=choice(f,corner,['Top left','Top right','Bottom left','Bottom right'],13)
    f=row()
    ttk.Label(f,text='Width %').pack(side='left')
    width=choice(f,size,[20,25,33],4)
    mixes=[]
    for label,var in zip(('System %','Mic %'),gains):
        ttk.Label(f,text=label).pack(side='left',padx=5)
        mixes.append(choice(f,var,[0,10,25,50,75,100,125,150,175,200],5))
    ttk.Label(row(),text='Preview opens the selected camera. The MP4 has a fixed inset. System audio includes other apps.\nMix affects the movie only. Meters show input. Enabled sources keep their original WAVs.',wraplength=470).pack()
    f=row();meters={}
    for label in ('System','Microphone'):
        ttk.Label(f,text=label).pack(side='left')
        meters[label]=ttk.Progressbar(f,length=120);meters[label].pack(side='left',padx=5)
    f=row()
    ttk.Label(f,text='Frames/sec').pack(side='left')
    rate=ttk.Combobox(f,textvariable=fps,values=(30,60),width=5,state='readonly');rate.pack(side='left')
    ttk.Label(f,text='   Quality').pack(side='left')
    preset=ttk.Combobox(f,textvariable=quality,values=('Standard','High','Very high'),width=12,state='readonly');preset.pack(side='left')
    def browse():
        path=filedialog.askdirectory(parent=w,title='Save recordings in')
        if path:
            dest.set(path);prefs.parent.mkdir(parents=True,exist_ok=True)
            prefs.write_text(json.dumps(dict(folder=path)),encoding='utf8')
    folder_btn=btn(f,'Folder…',browse)
    ttk.Label(row(),textvariable=dest,wraplength=480).pack()
    tk.Label(w,textvariable=status,bg='#171923',fg='#54e4ed',font=('Segoe UI',12,'bold'),wraplength=490).pack(pady=4)
    f=row()
    def update():
        locked=bool(take or busy or armed)
        for c in [reload_btn,preview_btn,folder_btn,repair,scan,*checks]:c.configure(state='disabled' if locked else 'normal')
        for c in (pick,rate,preset,cam,place,width,*mixes):c.configure(state='disabled' if locked else 'readonly')
        start.configure(text='Pause  F9' if take and take.process else 'Resume  F9' if take else 'Record  F9',
                        state='disabled' if busy or armed else 'normal')
        stop.configure(text='Cancel  F10' if armed else 'Stop  F10',state='normal' if (armed or take) and not busy else 'disabled')
        mark.configure(state='normal' if take and take.process and not busy else 'disabled')
    def countdown(n,token):
        nonlocal armed,busy,take
        if not armed or token!=generation:return
        if n:
            status.set(f'Recording in {n}…   F10 cancels')
            w.after(1000,lambda:countdown(n-1,token));return
        armed=False
        try:
            src=choices[target.get()]
            if sources().get(target.get())!=src:raise ValueError('Source changed. Refresh and select it again.')
            take=rec.Take(dest.get(),src,cursor.get(),fps.get(),system.get(),mic.get(),
                          {'Standard':24,'High':20,'Very high':16}[quality.get()],editable=editable.get(),**options())
            busy=True;status.set('Starting capture…');worker('started',take.start)
        except Exception as ex:events.put(('error',str(ex)))
        update()
    def toggle():
        nonlocal armed,busy,generation
        if busy or armed:return
        if take:
            busy=True;status.set('Saving segment…')
            if take.process:worker('paused',take.pause)
            else:worker('started',take.start)
        elif target.get() in choices:
            generation+=1;armed=True;countdown(3,generation)
        else:status.set('Choose a source first.')
        update()
    def finish():
        nonlocal armed,busy
        if busy:return
        if armed:armed=False;status.set('Cancelled')
        elif take:busy=True;status.set('Saving recording…');worker('finished',take.finish)
        update()
    def marker():
        if take and take.process and not busy:
            try:take.mark()
            except OSError as exc:
                note.set(f'Marker could not be saved: {exc}')
                return
            note.set(f'Highlight {len(take.markers)} at {take.markers[-1]:.2f} s')
    start=btn(f,'Record  F9',toggle);mark=btn(f,'Highlight  F8',marker);stop=btn(f,'Stop  F10',finish)
    def close():
        if busy or take or armed:note.set('Stop or cancel before closing.');return
        quit_keys.set();w.destroy()
    btn(f,'Close',close)
    def recover():
        nonlocal busy
        folder=filedialog.askdirectory(parent=w,title='Choose a take folder containing numbered segments')
        if not folder:return
        busy=True;status.set('Checking completed segments…');update()
        worker('recovered',lambda:rec.recover(folder))
    repair=btn(f,'Recover…',recover)
    ttk.Label(row(),textvariable=note,wraplength=480).pack()
    w.protocol('WM_DELETE_WINDOW',close)
    def poll():
        nonlocal busy,take
        while not events.empty():
            kind,value=events.get()
            if kind=='key':
                if value==1:marker()
                elif value==2 and (take or w.focus_displayof() and w.focus_displayof().winfo_toplevel()==w):toggle()
                elif value==3:finish()
                continue
            if kind=='warning':note.set(value);continue
            busy=False
            if kind=='devices':
                cam.configure(values=['Off',*value])
                if camera.get() not in value:camera.set('Off')
                status.set('Choose a webcam and Preview.' if value else 'No cameras found. Connect one and try again.')
            elif kind=='image':
                canvas.image=tk.PhotoImage(data=value);canvas.delete('all')
                canvas.create_image(180,101,image=canvas.image)
                status.set('Check the picture and audio choices before recording.')
            elif kind=='paused':status.set('Paused · Resume or Stop to finish')
            elif kind=='recovered':
                shelf.query.set('');shelf.collect([value])
                status.set('Recovered completed segments to My media')
                note.set(str(value))
            elif kind=='finished':
                take=None;shelf.query.set('');shelf.collect([value])
                project=value.with_name('Editable.json')
                status.set('Open project → Editable.json for separate tracks' if project.exists() else 'Saved to My media')
                note.set(str(project if project.exists() else value))
                if append.get():shelf.insert([value],None)
            elif kind=='error':
                path=take.folder if take else None
                take=None;status.set('Recording unavailable')
                messagebox.showerror('Recorder',value+(f'\nRetained files in {path}' if path else ''),parent=w)
            update()
        running=take and take.process and not busy
        if running:
            if take.frame is not None and take.frame is not getattr(canvas,'last',None):
                canvas.last=take.frame
                canvas.image=tk.PhotoImage(data=canvas.last,format='PPM')
                canvas.delete('all')
                canvas.create_image(180,101,image=canvas.image)
            status.set(f'● Recording   {take.position():.1f} s    ·    F10 stops')
            if take.process.poll() is not None or (take.audio and take.audio.error):finish()
        w.title('● Recording · F10 stops' if running else 'Record · ReelChisel')
        for name,meter in meters.items():meter['value']=take.audio.levels.get(name,0) if running and take.audio else 0
        if w.winfo_exists():w.after(100,poll)
    threading.Thread(target=shortcuts,args=(quit_keys,events),daemon=True).start()
    update();poll()
