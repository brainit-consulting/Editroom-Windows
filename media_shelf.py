"""Local media shelf. Only explicit timeline placements enter the project or MCP."""
from storage import settings_root
import tracks
import configparser, json, os, queue, subprocess, threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, font, filedialog as fd

VIDEO={'.mp4','.mkv','.mov','.webm','.avi','.flv','.m4v','.ts','.mts','.m2ts','.wmv','.mpg','.mpeg'}
BG='#1c2126'

def ini(path):
    cfg=configparser.ConfigParser(interpolation=None,strict=False)
    try:cfg.read(path,encoding='utf-8-sig')
    except (configparser.Error,UnicodeError):return configparser.ConfigParser()
    return cfg

def detect(base):
    profiles=base/'basic/profiles'
    for name in ('user.ini','global.ini'):
        active=ini(base/name).get('Basic','ProfileDir',fallback='')
        if active and (profiles/active/'basic.ini').is_file():break
    else:
        choices=list(profiles.glob('*/basic.ini'))
        if len(choices)!=1:return None
        active=choices[0].parent.name
    cfg=ini(profiles/active/'basic.ini')
    advanced=cfg.get('Output','Mode',fallback='Simple').lower()=='advanced'
    key='FFFilePath' if cfg.get('AdvOut','RecType',fallback='').lower()=='ffmpeg' else 'RecFilePath'
    raw=cfg.get('AdvOut',key,fallback='') if advanced else cfg.get('SimpleOutput','FilePath',fallback='')
    return Path(os.path.expandvars(raw)) if raw else None

class Shelf:
    def __init__(self,root,status):
        self.root=root
        self.status=status
        self.file=Path(os.environ.get('EDITROOM_MEDIA_HOME',settings_root()))/'media.json'
        try:data=json.loads(self.file.read_text(encoding='utf8'))
        except (OSError,ValueError):data={}
        self.paths=[Path(p) for p in data.get('files',[])]
        self.override=data.get('folder','')
        self.obs=False
        self.sequence=[]
        self.images={}
        self.pending=set()
        self.results=queue.Queue()
        self.drag=None
        metrics=font.Font(root=root,family='Segoe UI',size=11)
        width=max(272,2*metrics.measure('OBS recordings')+70,metrics.measure('Folder…AutoRefresh')+96,metrics.measure('LibraryOBS recordings')+68)
        self.panel=p=tk.Frame(root,bg=BG,width=width)
        p.pack(side='left',fill='y',padx=(6,0),pady=6)
        p.pack_propagate(False)
        def label(text,size=10):
            w=tk.Label(p,text=text,bg=BG,fg='#f6f7f2',wraplength=width-24,justify='left',anchor='w',font=('Segoe UI',size))
            w.pack(fill='x',padx=12,pady=5)
            return w
        label('My media',16).configure(font=('Segoe UI Semibold',16))
        self.native=False
        self.drag_over=False
        self.hover=False
        self.zone_height=max(110,metrics.metrics('linespace')*4+36)
        z=self.importer=tk.Canvas(p,height=self.zone_height,highlightthickness=0,bg=BG,cursor='hand2',takefocus=True)
        z.pack(fill='x',padx=10,pady=(0,6))
        def browse(_):
            self.highlight(False)
            self.collect(fd.askopenfilenames(parent=root,title='Add to My media'))
            return 'break'
        for event in ('<Button-1>','<Return>','<space>'):z.bind(event,browse)
        for event in ('<Configure>','<FocusIn>','<FocusOut>'):z.bind(event,lambda _:self.paint_zone())
        def hover(on):
            self.hover=on;self.paint_zone()
        z.bind('<Enter>',lambda _:hover(True));z.bind('<Leave>',lambda _:hover(False))
        from recorder_ui import open_recorder
        self.capture=tk.Frame(p,bg=BG);self.capture.pack(fill='x',padx=10,pady=(0,5))
        self.record=tk.Button(self.capture,text='Record…',command=lambda:open_recorder(self))
        self.rough=tk.Button(self.capture,text='Rough cut…')
        for button in (self.record,self.rough):button.pack(side='left',expand=True,fill='x')
        self.tabs=tabs=tk.Frame(p,bg=BG)
        tabs.pack(fill='x',padx=10)
        for title,cmd in [('Library',lambda:self.show(False)),('OBS recordings',lambda:self.show(True))]:
            tk.Button(tabs,text=title,command=cmd).pack(side='left',expand=True,fill='x')
        self.info=label('')
        self.options=tk.Frame(p,bg=BG)
        for title,cmd in [('Folder…',self.choose),('Auto',lambda:self.folder('')),('Refresh',lambda:self.show(True))]:
            tk.Button(self.options,text=title,command=cmd).pack(side='left')
        self.query=tk.StringVar()
        self.search=tk.Entry(p,textvariable=self.query,bg='#252a30',fg='white',insertbackground='white',relief='flat',highlightthickness=1,highlightbackground='#50575e',highlightcolor='#d6ff54')
        self.search.pack(fill='x',padx=12,pady=5)
        self.query.trace_add('write',lambda *_:self.populate())
        tk.Button(p,text='+ Add to timeline',command=self.append,bg='#98e4d3').pack(side='bottom',fill='x',padx=10,pady=8)
        self.broll=tk.Button(p,text='Add B-roll')
        self.broll.pack(side='bottom',fill='x',padx=10)
        self.overlay=tk.Button(p,text="Add image overlay")
        self.overlay.pack(side="bottom",fill="x",padx=10)
        self.action=tk.Button(p,command=self.manage)
        self.action.pack(side='bottom',fill='x',padx=10)
        label('Drag to the timeline or double-click')
        style=ttk.Style(root)
        style.layout('Media.Treeview',[('Treeview.treearea',{'sticky':'nswe'})])
        style.configure('Media.Treeview',rowheight=68,background=BG,fieldbackground=BG,foreground='white',borderwidth=0)
        style.map('Media.Treeview',background=[('selected','#496313')],foreground=[('selected','white')])
        scroll=ttk.Scrollbar(p)
        scroll.pack(side='right',fill='y')
        self.tree=w=ttk.Treeview(p,show='tree',style='Media.Treeview',selectmode='extended',yscrollcommand=scroll.set)
        w.column('#0',width=225,minwidth=50)
        scroll.configure(command=w.yview)
        w.pack(fill='both',expand=True,padx=(5,0))
        w.bind('<Double-1>',lambda _:self.append())
        w.bind('<Return>',lambda _:self.append())
        w.bind('<ButtonPress-1>',lambda e:setattr(self,'drag',(e.x_root,e.y_root) if w.identify_row(e.y) else None))
        w.bind('<B1-Motion>',self.motion)
        w.bind('<ButtonRelease-1>',self.release)
        w.bind('<<TreeviewSelect>>',lambda _:status.set(str(self.selected()[0])) if self.selected() else None)
        self.show(False)
        self.tick()

    def save(self):
        self.file.parent.mkdir(parents=True,exist_ok=True)
        tmp=self.file.with_suffix('.tmp')
        tmp.write_text(json.dumps(dict(folder=self.override,files=list(map(str,self.paths)))),encoding='utf8')
        tmp.replace(self.file)

    def choose(self):
        path=fd.askdirectory(title='Recording folder for ReelChisel',initialdir=str(self.base) if self.base.is_dir() else None)
        if path:self.folder(path)

    def folder(self,path):
        self.images={k:v for k,v in self.images.items() if v}
        self.override=path
        self.save()
        self.show(True)

    def show(self,obs):
        self.obs=obs
        self.options.pack_forget()
        if obs:
            self.images={k:v for k,v in self.images.items() if v}
            self.options.pack(before=self.search,padx=10)
            found=detect(Path(os.environ['APPDATA'])/'obs-studio') if not self.override else None
            self.base=Path(self.override) if self.override else found or Path.home()/'Videos'
            kind='Custom' if self.override else 'OBS' if found else 'Videos fallback'
            title=f'{kind} · {self.base}'
            try:
                self.items=sorted((p for p in self.base.iterdir() if p.suffix.lower() in VIDEO and p.is_file()),key=lambda p:p.stat().st_mtime,reverse=True)
            except OSError:
                self.items=[]
                title+=' (unavailable, choose Folder)'
            self.action.configure(text='Keep in library')
        else:
            self.items=self.paths
            title='Local library · shared across projects'
            self.action.configure(text='Remove from library')
        self.info.configure(text=(title if len(title)<44 else title[:15]+'…'+title[-24:])+'\nFilter by filename')
        self.query.set('')

    def populate(self):
        self.tree.delete(*self.tree.get_children())
        self.visible=[p for p in self.items if self.query.get().casefold() in p.name.casefold()]
        for i,p in enumerate(self.visible):
            name=p.name
            self.tree.insert('','end',iid=str(i),text='  '+(name if len(name)<=15 else name[:6]+'…'+name[-10:]),image=self.images.get(p,''))
        if not self.visible:self.status.set('Drop files into My media or click the outlined area to browse.' if not self.obs and not self.query.get() else 'No matching media. Change the filter or choose an OBS folder.')

    def selected(self):return [self.visible[int(i)] for i in self.tree.selection()]

    def collect(self,files):
        valid=[Path(p).absolute() for p in files if Path(p).suffix.lower() in (VIDEO|tracks.IMAGES|tracks.AUDIO) and Path(p).is_file()]
        if not files:return
        self.paths=list(dict.fromkeys(valid+self.paths))
        self.save()
        self.show(False)
        self.tree.selection_set([str(self.paths.index(p)) for p in valid])
        self.status.set(f'{len(valid)} media files selected · {len(files)-len(valid)} skipped. Drag to the timeline to edit.')

    def manage(self):
        picked=self.selected()
        if self.obs:self.collect(picked)
        else:
            self.paths=[p for p in self.paths if p not in picked]
            self.save()
            self.show(False)

    def append(self):
        if self.selected():self.insert(self.selected(),None)
        else:self.status.set('Select media first.')

    def paint_zone(self):
        z=self.importer
        width=z.winfo_width();height=z.winfo_height();x=width/2
        z.delete('all')
        active=self.drag_over
        focus=z.focus_get()==z
        edge='#ffd57b' if focus and not active else '#d6ff54'
        fill='#42571a' if active else '#303b20' if self.hover or focus else '#20271b'
        z.create_rectangle(2,2,width-3,height-3,fill=fill,outline=edge,width=2,dash=() if active else (7,4))
        y=height*.24
        z.create_line(x-14,y+3,x-14,y+10,x+14,y+10,x+14,y+3,fill=edge,width=2)
        z.create_line(x,y+4,x,y-12,fill=edge,width=2)
        z.create_line(x-7,y-5,x,y-12,x+7,y-5,fill=edge,width=2)
        title='Release to import' if active else 'Drop media here' if self.native else 'Import media'
        z.create_text(x,height*.51,text=title,font=('Segoe UI Semibold',13),fill='white')
        z.create_text(x,height*.70,text='Video   /   Images   /   Audio',font=('Segoe UI',10),fill='#e1e7db')
        z.create_text(x,height*.86,text='Add to My media' if active else 'Click to browse files',font=('Segoe UI Semibold',10),fill=edge)

    def highlight(self,on):
        self.drag_over=on
        self.paint_zone()
        return 'copy'

    def connect(self,timeline,box,insert,boundary):
        self.line,self.box,self.insert,self.boundary=timeline,box,insert,boundary
        try:
            from tkinterdnd2 import TkinterDnD,DND_FILES
            TkinterDnD._require(self.root)
        except (ImportError,RuntimeError,tk.TclError):
            self.paint_zone()
            return
        def drop(e):
            self.highlight(False)
            files=self.root.tk.splitlist(e.data)
            if e.widget in (timeline,box):
                self.place(list(map(Path,files)),self.location(e.x_root,e.y_root),e.x_root,e.y_root)
            else:self.collect(files)
            return 'copy'
        for w in (self.panel,self.tree,self.importer,timeline,box):
            w.drop_target_register(DND_FILES)
            w.dnd_bind('<<Drop>>',drop)
            if w not in (timeline,box):
                w.dnd_bind('<<DropEnter>>',lambda _:self.highlight(True))
                w.dnd_bind('<<DropPosition>>',lambda _:'copy')
                w.dnd_bind('<<DropLeave>>',lambda _:self.highlight(False))
        self.native=True
        self.paint_zone()

    def location(self,x,y):
        # A Windows mouse grab can report the source widget during a drag.
        w=next((v for v in (self.line,self.box) if v.winfo_ismapped()
                and 0<=x-v.winfo_rootx()<v.winfo_width()
                and 0<=y-v.winfo_rooty()<v.winfo_height()),None)
        if w is self.line:return self.boundary(x-w.winfo_rootx())
        if w is self.box:
            local=y-w.winfo_rooty()
            i=w.nearest(local)
            b=w.bbox(i) if w.size() else None
            return i+int(local>b[1]+b[3]/2) if b else 0
        return None

    def place(self,paths,i,x,y):
        at=None
        if self.line.winfo_rooty()<=y<self.line.winfo_rooty()+self.line.winfo_height():
            at=max(0,min(1,(x-self.line.winfo_rootx())/self.line.winfo_width()))*self.duration()
        self.insert(paths,i,at)

    def motion(self,e):
        if not self.drag:return
        self.line.delete('drop')
        i=self.location(e.x_root,e.y_root)
        self.tree.configure(cursor='plus' if i is not None else 'hand2')
        if i is not None:
            x=self.boundary(None,i)
            if self.selected() and all(tracks.sound(p) for p in self.selected()):
                x=e.x_root-self.line.winfo_rootx()
            self.line.create_line(x,0,x,70,width=5,fill='#b4ffcd',tags='drop')
            self.status.set('Release to place audio at this time' if self.selected() and tracks.sound(self.selected()[0]) else f'Release to insert at position {i+1}')

        return 'break'

    def release(self,e):
        self.line.delete('drop')
        self.tree.configure(cursor='')
        i=self.location(e.x_root,e.y_root)
        if self.drag and i is not None:self.place(self.selected(),i,e.x_root,e.y_root)
        self.drag=None

    def thumbnail(self,p):
        try:
            data=tracks.waveform(p,96,54) if tracks.sound(p) else subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-frames:v','1','-vf','scale=96:54:force_original_aspect_ratio=decrease,pad=96:54:(ow-iw)/2:(oh-ih)/2','-f','image2pipe','-c:v','png','-'],stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW,timeout=10)
        except (OSError,subprocess.SubprocessError):data=None
        self.results.put((p,data))

    def tick(self):
        if not self.results.empty():
            p,data=self.results.get()
            self.pending.discard(p)
            self.images[p]=tk.PhotoImage(data=data,format='png') if data else ''
            if p in self.sequence:self.redraw()
            if p in self.visible:self.tree.item(str(self.visible.index(p)),image=self.images[p])
        if not self.pending:
            for y in range(4,self.tree.winfo_height(),32):
                i=self.tree.identify_row(y)
                if i and self.visible[int(i)] not in self.images:
                    p=self.visible[int(i)]
                    self.pending.add(p)
                    threading.Thread(target=self.thumbnail,args=(p,),daemon=True).start()
                    break
        if not self.pending:
            for p in self.sequence:
                if p not in self.images:
                    self.pending.add(p)
                    threading.Thread(target=self.thumbnail,args=(p,),daemon=True).start()
                    break
        self.root.after(150,self.tick)
