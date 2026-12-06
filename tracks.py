"""Timed image and sound layers, shared by the editor, renderer and agent."""
from pathlib import Path
import re,json,math,subprocess as sp,threading,queue
import tkinter as tk
from tkinter import colorchooser,ttk,filedialog as fd,messagebox as mb
import narration

IMAGES={'.jpg','.jpeg','.png','.webp','.bmp','.tif','.tiff'}
AUDIO={'.wav','.mp3','.m4a','.aac','.flac','.ogg','.opus','.wma','.aif','.aiff'}
MOTION=('Still','Zoom in','Zoom out','Pan left','Pan right')
VISUAL=('B-roll','Overlay')
SOUNDS=('Music','Effects')
import looks
import motion_keys as mk
import tutorial, titles, captions
KINDS=VISUAL+SOUNDS+(tutorial.KIND,titles.KIND,captions.KIND)
FRAMING=('Fill 16:9','Original shape')
BORDERS=('Auto','On','Off')
CYAN='#28EDFF'

def footage(path):
    if image(path) or sound(path):raise ValueError('Choose moving video for B-roll.')
    data=json.loads(narration.execute(['ffprobe','-v','error','-show_streams','-show_format','-of','json',path]))
    video=next((s for s in data['streams'] if s['codec_type']=='video' and not s.get('disposition',{}).get('attached_pic')),None)
    if video is None:raise ValueError('B-roll needs a video stream.')
    duration=float(video.get('duration') or data['format'].get('duration',0))
    if not math.isfinite(duration) or duration<=0:raise ValueError('Cannot read video duration.')
    return duration,any(s['codec_type']=='audio' for s in data['streams'])

def visuals(layers):
    # Titles stay above moving cutaways. Preserve insertion order within each type.
    return [c for kind in VISUAL for c in layers if c['kind']==kind]

PROMPT='Create a two-minute promotional video using these photographs and video clips. Add gentle transitions, write and generate a voiceover, synchronize it with the visuals, and add background music.'

def image(path):return Path(path).suffix.lower() in IMAGES
def sound(path):return Path(path).suffix.lower() in AUDIO
def length(rows):return sum(c['end']-c['start'] for c in rows)

def number(value,lo,hi,label):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not lo<=value<=hi:
        raise ValueError(f'{label} must be between {lo:g} and {hi:g}.')
    return float(value)

def photo(c):
    if c.get('motion','Still') not in MOTION:raise ValueError('Unknown photo motion')
    number(c['end']-c['start'],.04,86400,'Photo duration')
    return c

def motion(c,size,fps,frames,fraction=None):
    mode=photo(c).get('motion','Still')
    if mode=='Still':return ''
    progress=str(min(1,max(0,fraction))) if fraction is not None else f'on/{max(1,frames-1)}'
    z={'Zoom in':f'1+0.18*({progress})','Zoom out':f'1.18-0.18*({progress})'}.get(mode,'1.18')
    x={'Pan left':f'(iw-iw/zoom)*(1-({progress}))','Pan right':f'(iw-iw/zoom)*({progress})'}.get(mode,'(iw-iw/zoom)/2')
    return f",scale=3840:-2,zoompan=z='{z}':x='{x}':y='(ih-ih/zoom)/2':d={frames}:s={size.replace(':','x')}:fps={fps}"

MIX_FLAGS=('mute','solo','locked')
MIXABLE=SOUNDS+('B-roll',)

def audible(c,solo):
    return not c.get('mute') and (not solo or c.get('solo',False))

def make(path,kind,at,**opts):
    if kind==captions.KIND:return captions.make(at=at,**opts)
    if kind==titles.KIND:return titles.make(at=at,**opts)
    if kind=='Tutorial':return tutorial.make(at,**opts)
    path=str(Path(path).resolve())
    if kind not in KINDS:raise ValueError('Choose B-roll, Overlay, Music or Effects.')
    if kind=='Overlay':
        if not image(path):raise ValueError('Choose a still image for an overlay.')
        narration.execute(['ffmpeg','-v','error','-i',path,'-frames:v','1','-f','null','-'])
        item=dict(duration=5.,width=30.,x=95.,y=5.,opacity=1.)
        limits=dict(width=(1,100),x=(0,100),y=(0,100),opacity=(0,1))
    elif kind=='B-roll':
        source,audio=footage(path)
        item=dict(duration=source-float(opts.get('trim',0)),trim=0.,width=100.,x=50.,y=50.,opacity=1.,gain=0.,framing=FRAMING[0],border='Auto',border_color=CYAN,thickness=2.,radius=9.)
        limits=dict(trim=(0,source),width=(1,100),x=(0,100),y=(0,100),opacity=(0,1),gain=(0,4),thickness=(.1,15),radius=(0,50))
    else:
        source=narration.duration(path)
        item=dict(duration=source-opts.get('trim',0),trim=0.,gain=.35 if kind=='Music' else 1.,fade_in=0.,fade_out=0.,duck=kind=='Music')
        limits=dict(trim=(0,source),gain=(0,4),fade_in=(0,86400),fade_out=(0,86400))
    if kind in MIXABLE:
        for flag in MIX_FLAGS:
            value=opts.pop(flag,False)
            if type(value) is not bool:raise ValueError(flag+' must be on or off')
            if value:item[flag]=True
    if kind in VISUAL:
        mk.check(opts)
        for field in ('transforms','curve'):
            if field in opts:item[field]=opts.pop(field)
    if kind=='B-roll' and 'look' in opts:item=looks.apply(item,opts.pop('look'))
    if set(opts)-set(item):raise ValueError('Unsupported layer settings')
    item.update(opts)
    for key,bounds in dict(limits,duration=(.001,86400)).items():item[key]=number(item[key],*bounds,key)
    if kind=='B-roll':
        if item['border'] not in BORDERS:raise ValueError('Choose Auto, On or Off for the border.')
        if not re.fullmatch(r'#[0-9a-fA-F]{6}',str(item['border_color'])):raise ValueError('Choose a six-digit hex border colour.')
        if item['framing'] not in FRAMING:raise ValueError('Choose a B-roll framing option.')
        if item['trim']+item['duration']>source+.001:raise ValueError(f'Trim plus duration exceeds the {source:.3f} second video. Shorten the duration.')
        if item['gain'] and not audio:raise ValueError('This video has no sound. Set volume to zero.')
    if kind in SOUNDS:
        if not isinstance(item['duck'],bool):raise ValueError('Choose whether to lower sound during narration.')
        if item['trim']+item['duration']>source+.001:raise ValueError('Trim and duration exceed the source recording.')
        if item['fade_in']+item['fade_out']>item['duration']+.001:raise ValueError('Fades exceed the selected duration.')
    return dict(path=path,kind=kind,at=number(at,0,86400,'Start'),**item)

def load(items,folder):
    out=[]
    replacements={}
    for item in items:
        if item['kind']=='B-roll' and 'border' not in item:
            item=dict(item,border='Off')  # Preserve the appearance of 0.6.0 projects.
        if item['kind'] in ('Tutorial',titles.KIND,captions.KIND):out.append(make(**item));continue
        old=item['path']
        path=replacements.get(old,folder/old)
        if not path.is_file():
            chosen=fd.askopenfilename(title='Locate '+path.name,initialdir=str(folder))
            if not chosen:return None
            path=replacements[old]=Path(chosen)
        out.append(make(**dict(item,path=str(path))))
    return out

def border_graph(i,c):
    # Generate the rounded rectangle once at the actual scaled dimensions.
    # Framesync repeats the two static masks while the underlying video advances.
    rgb=[int(c['border_color'][j:j+2],16) for j in (1,3,5)]
    short='min(W,H)'
    radius=f"({short}*{c['radius']}/100)"
    stroke=f"max(1,{short}*{c['thickness']}/100)"
    dx=f'(abs(X+.5-W/2)-W/2+{radius})'
    dy=f'(abs(Y+.5-H/2)-H/2+{radius})'
    distance=f'(hypot(max({dx},0),max({dy},0))+min(max({dx},{dy}),0)-{radius})'
    # A narrow dark keyline keeps the chosen colour visible over bright footage.
    edge=f'max(.5,{stroke}*.24)'
    color=f'between({distance},-{stroke}-{edge},-{edge})'
    channels=':'.join(f"{key}='{v}*{color}'" for key,v in zip('rgb',rgb))
    return [
        f'[scaled{i}]split[clip{i}][sample{i}]',
        f'[sample{i}]trim=end_frame=1,split[outer{i}][ring{i}]',
        f"[outer{i}]format=gray,geq=lum='255*clip(.5-{distance},0,1)'[mask{i}]",
        f"[ring{i}]format=gbrap,geq={channels}:a='255*clip(.5+{distance}+{stroke}+2*{edge},0,1)'[edge{i}]",
        f'[clip{i}][edge{i}]overlay=format=rgb[lined{i}]',
        f'[lined{i}][mask{i}]alphamerge[framed{i}]'
    ]

def composite(source,overlays,size,first,instant=False,fps="30"):
    args=[];filters=[]
    width,height=map(int,size.split(':'))
    for i,c in enumerate(overlays):
        w=max(2,round(width*number(c['width'],1,100,'Width')/100))
        x=number(c['x'],0,100,'X')/100
        y=number(c['y'],0,100,'Y')/100
        alpha=number(c['opacity'],0,1,'Opacity')
        at=number(c['at'],0,86400,'Start')
        end=at+number(c['duration'],.001,86400,'Duration')
        stream='v';prefix=''
        scale=f'scale={w}:{height}:force_original_aspect_ratio=decrease'
        if c['kind']=='B-roll':
            stream='V:0'
            seek=c['trim']+c.get('elapsed',0)
            # Leave a short lead-in so scrubbing near EOF still has a frame.
            lead=min(seek,.25) if instant else 0
            args+=['-ss',str(seek-lead),'-t',str(c['duration']+lead)]
            shift=0 if instant else at
            if instant:prefix=f'tpad=stop_mode=clone:stop_duration=0.25,trim=start={lead},'
            prefix+=f'settb=AVTB,setpts=PTS-STARTPTS+{shift}/TB,'
            if c['framing']==FRAMING[0]:
                h=max(2,round(w*height/width))
                scale=f'scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}'
        moving='transforms' in c
        if moving and not instant and c['kind']=='Overlay':
            args+=['-loop','1','-framerate',str(fps),'-t',str(c['duration'])]
            prefix=f'setpts=PTS-STARTPTS+{at}/TB,'
        if (moving or c.get('look',{}).get('shake')) and not instant and c['kind']=='B-roll':prefix+=f'fps={fps},'
        args+=['-i',c['path']]
        frame=c.get('border','Off')
        framed=c['kind']=='B-roll' and (frame=='On' or (frame=='Auto' and c['width']<100))
        effect=looks.filters(c,fps,c.get('elapsed',0) if instant else None)
        filters.append(f'[{first+i}:{stream}]{prefix}{scale},setsar=1{effect},format=rgba[scaled{i}]')
        if framed:filters.extend(border_graph(i,c))
        label='framed' if framed else 'scaled'
        filters.append(f'[{label}{i}]colorchannelmixer=aa={alpha}[logo{i}]')
        if moving:
            sample=100*c.get('elapsed',0)/c['duration'] if instant else None
            effect=mk.transform(c,size,fps,c['duration'],sample,f'move{i}')
            filters.append(f'[logo{i}]'+effect+f'[moving{i}]')
            enable='' if instant else f":enable='gte(t,{at})*lt(t,{end})'"
            filters.append(f'{source}[moving{i}]overlay=eof_action=repeat{enable}[paint{i}]')
            source=f'[paint{i}]'
            continue
        enable='' if instant else f":enable='gte(t,{at})*lt(t,{end})'"
        filters.append(f'{source}[logo{i}]overlay=x=(W-w)*{x}:y=(H-h)*{y}:eof_action=repeat{enable}[paint{i}]')
        source=f'[paint{i}]'
    return args,filters,source

def waveform(path,width,height):
    return sp.check_output(['ffmpeg','-v','error','-i',str(path),'-filter_complex',f'aformat=channel_layouts=mono,showwavespic=s={width}x{height}:colors=0x72e9d2:scale=sqrt','-frames:v','1','-f','image2pipe','-c:v','png','-'],stderr=sp.DEVNULL,creationflags=sp.CREATE_NO_WINDOW,timeout=45)

def dialog(root,rows,layers,selected,refresh,position,initial=None,cue_editor=None):
    w=tk.Toplevel(root);w.title('Tracks and photos');w.transient(root);w.grab_set()
    pane=ttk.Frame(w,padding=14);pane.pack(fill='both',expand=True)
    ttk.Label(pane,text='Tracks and photos',font=('Segoe UI',16,'bold')).pack(anchor='w')
    ttk.Label(pane,text='Times are in seconds. Only the part inside the movie is exported. Image overlays stay above B-roll.').pack(anchor='w')
    box=tk.Listbox(pane,width=74,height=4,exportselection=False);box.pack(fill='x',pady=8)
    form=ttk.Frame(pane);form.pack(fill='x')
    actions=ttk.Frame(pane);actions.pack(fill='x',pady=8)
    def reload(index=0):
        box.delete(0,'end')
        photos[:]=[i for i,c in enumerate(rows) if image(c['path'])]
        for i in photos:box.insert('end',f"Photo · clip {i+1}    {Path(rows[i]['path']).name}")
        for c in layers:box.insert('end',''.join(k.upper()+' ' for k in MIX_FLAGS if c.get(k))+f"{c['kind']}    {c['at']:.2f}–{c['at']+c['duration']:.2f}    {Path(c['path']).name}")
        if box.size():
            index=max(0,min(index,box.size()-1));box.selection_set(index);box.see(index)
        select()
    photos=[]
    def add(kind):
        path=fd.askopenfilename(parent=w,title='Add '+kind.lower())
        if path:
            layers.append(make(path,kind,position()));refresh(selected());reload(len(photos)+len(layers)-1)
    def select(*_):
        for child in form.winfo_children():child.destroy()
        if not box.curselection():return
        n=box.curselection()[0];i=n-len(photos)
        still=i<0
        item=rows[photos[n]] if still else layers[i]
        if item.get('kind')==captions.KIND:
            ttk.Button(form,text='Edit captions',command=lambda:(w.destroy(),cue_editor(i))).pack()
            return
        if item.get('kind')==titles.KIND:
            ttk.Button(form,text='Edit title',command=lambda:(w.destroy(),cue_editor(i))).pack()
            return
        if item.get('kind')=='Tutorial':
            def remove_cue():
                layers.pop(i);refresh(selected());reload()
            ttk.Button(form,text='Edit pointer',command=lambda:(w.destroy(),cue_editor(i))).pack()
            ttk.Button(form,text='Remove pointer',command=remove_cue).pack()
            return
        values={}
        def field(key,title,value,choices=None):
            line=ttk.Frame(form);line.pack(fill='x',pady=2)
            ttk.Label(line,text=title,width=32).pack(side='left')
            var=values[key]=tk.StringVar(value=str(value))
            entry=ttk.Combobox(line,textvariable=var,values=choices,state='readonly') if choices else ttk.Entry(line,textvariable=var)
            entry.pack(side='left',fill='x',expand=True)
        if still:
            field('duration','Display duration',item['end']-item['start'])
            field('motion','Camera movement',item.get('motion','Still'),MOTION)
        else:
            if item['kind'] in SOUNDS:field('kind','Audio track',item['kind'],SOUNDS)
            if item['kind']=='B-roll':
                field('framing','Framing',item['framing'],FRAMING)
                bar=ttk.Frame(form);bar.pack(fill='x',pady=4)
                ttk.Label(bar,text='Border').pack(side='left')
                mode=values['border']=tk.StringVar(value=item['border'])
                ttk.Combobox(bar,textvariable=mode,values=BORDERS,width=6,state='readonly').pack(side='left',padx=4)
                tint=values['border_color']=tk.StringVar(value=item['border_color'])
                def choose():
                    picked=colorchooser.askcolor(tint.get(),parent=w,title='B-roll border colour')[1]
                    if picked:tint.set(picked);swatch.configure(bg=picked)
                swatch=tk.Button(bar,text='Colour…',bg=tint.get(),command=choose)
                swatch.pack(side='left',padx=4)
                for key,title in [('thickness','Weight %'),('radius','Corners %')]:
                    ttk.Label(bar,text=title).pack(side='left',padx=4)
                    values[key]=tk.StringVar(value=str(item[key]))
                    ttk.Entry(bar,textvariable=values[key],width=5).pack(side='left')
                def reset():
                    mode.set('Auto');tint.set(CYAN);swatch.configure(bg=CYAN)
                    values['thickness'].set('2');values['radius'].set('9')
                ttk.Button(bar,text='Reset',command=reset).pack(side='left',padx=5)
                ttk.Label(form,text='Auto frames widths below 100%. Weight and corners scale with the shorter side.').pack(anchor='w')
                ttk.Label(form,text='Volume 0 keeps only the main mix. Reduce width for picture in picture.').pack(anchor='w')
            for key,title in [('at','Timeline start'),('trim','Trim from source start'),('duration','Duration'),('gain','Volume (1 = original)'),('fade_in','Fade in'),('fade_out','Fade out'),('width','Width (% of frame)'),('x','Horizontal (0 left, 100 right)'),('y','Vertical (0 top, 100 bottom)'),('opacity','Opacity (0–1)')]:
                if key in item:field(key,title,item[key])
            if 'duck' in item:
                values['duck']=tk.BooleanVar(value=item['duck'])
                ttk.Checkbutton(form,text='Lower during narration using each voice’s background level',variable=values['duck']).pack(anchor='w')
        if item.get('kind') in MIXABLE:
            switches=ttk.Frame(form)
            switches.pack(fill='x')
            for key,title in zip(MIX_FLAGS,('Mute','Solo (also on export)','Lock layer')):
                values[key]=tk.BooleanVar(w,item.get(key,False))
                ttk.Checkbutton(switches,text=title,variable=values[key]).pack(side='left',padx=4)
        def apply():
            if not still and item.get('locked') and values['locked'].get():
                raise ValueError('Clear Lock layer before applying changes.')
            opts={k:v.get() if k in MIX_FLAGS or k in ('kind','duck','motion','framing','border','border_color') else float(v.get()) for k,v in values.items()}
            if still:
                rows[photos[n]]=photo(dict(item,end=item['start']+opts['duration'],motion=opts['motion']))
            else:layers[i]=make(**dict(item,**opts))
            refresh(photos[n] if still else selected());reload(n)
        def remove():
            if layers[i].get("locked"):raise ValueError("Unlock this layer before removing it.")
            layers.pop(i);refresh(selected());reload(n)
        row=ttk.Frame(form);row.pack(fill='x',pady=5)
        ttk.Button(row,text='Apply changes',command=apply).pack(side='left')
        if not still:ttk.Button(row,text='Remove layer',command=remove).pack(side='left')
    box.bind('<<ListboxSelect>>',select)
    for kind in VISUAL+SOUNDS:ttk.Button(actions,text='Add '+(kind if kind=='B-roll' else kind.lower()),command=lambda k=kind:add(k)).pack(side='left',padx=2)
    ttk.Button(actions,text='Done',command=w.destroy).pack(side='right')
    reload()
    if initial is not None:reload(len(photos)+initial)
    elif selected() in photos:reload(photos.index(selected()))
    w.bind('<Escape>',lambda _:w.destroy())

class Bands:
    """Compact track display. Drag a block to move, double-click for exact settings."""
    def __init__(self,root,rows,layers,before,refresh,selected,edit,status):
        self.rows,self.layers,self.before=rows,layers,before
        self.refresh,self.selected,self.edit,self.status=refresh,selected,edit,status
        self.canvas=w=tk.Canvas(root,height=36,bg='#101820',highlightthickness=0,cursor='hand2')
        self.drag=None
        self.zoom,self.origin=1,0.
        self.point=lambda:0
        self.snap=tk.BooleanVar(w,True)
        self.active=None
        w.bind('<Button-3>',self.menu)
        for key,delta in [('Left',-.04),('Right',.04),('Shift-Left',-.5),('Shift-Right',.5)]:
            w.bind('<'+key+'>',lambda e,d=delta:self.action('move',d))
        w.bind('<Escape>',lambda e:self.cancel())
        self.images={};self.pending=set();self.results=queue.Queue()
        w.bind('<Configure>',lambda _:self.draw())
        w.bind('<Button-1>',self.begin)
        w.bind('<Alt-Button-1>',self.begin)
        w.bind('<B1-Motion>',self.move)
        w.bind('<ButtonRelease-1>',self.finish)
        w.bind('<Double-Button-1>',self.open)
        self.poll()

    def poll(self):
        if not self.results.empty():
            key,data=self.results.get()
            self.pending.discard(key)
            if len(self.images)>256:self.images.pop(next(iter(self.images)))
            self.images[key]=tk.PhotoImage(data=data,format='png') if data else None
            self.draw()
        self.canvas.after(150,self.poll)

    def wave(self,key):
        path,start,duration,width=key
        try:
            data=sp.check_output(['ffmpeg','-v','error','-ss',str(start),'-t',str(duration),'-i',path,'-filter_complex',f'aformat=channel_layouts=mono,aresample=8000,showwavespic=s={width}x20:colors=0x96f4db:scale=sqrt','-frames:v','1','-f','image2pipe','-c:v','png','-'],stderr=sp.DEVNULL,creationflags=sp.CREATE_NO_WINDOW,timeout=60)
        except (OSError,sp.SubprocessError):data=None
        self.results.put((key,data))

    def draw(self):
        w=self.canvas;w.delete('all')
        if not self.layers:
            w.pack_forget();return
        if not w.winfo_manager():w.pack(before=self.before,fill='x',padx=16)
        total=length(self.rows)
        if not total:
            w.configure(height=32)
            w.create_text(8,16,anchor='w',fill='white',text='Add a photo or video to set the movie length. Use Tracks to edit layers.')
            return
        pixels=max(1,w.winfo_width())*self.zoom
        self.scale=pixels/total
        y=0
        for kind,color in zip(KINDS,('#55469b','#775635','#174e57','#384880','#805825','#82426f','#116665')):
            items=[(i,c) for i,c in enumerate(self.layers) if c['kind']==kind]
            base=y
            ends=[]
            if kind==captions.KIND:items.sort(key=lambda pair:pair[1]['at'])
            for i,c in items:
                if kind==captions.KIND:
                    lane=next((j for j,end in enumerate(ends) if end<=c['at']),len(ends))
                    ends[lane:lane+1]=[c['at']+c['duration']]
                    y=base+34*lane
                tag='layer'+str(i)
                x=c['at']*self.scale
                end=min(total,c['at']+c['duration'])*self.scale
                label=kind+'   '+(c.get('label') or c.get('text','').split('\n')[0] or Path(c['path']).name)
                if x>=pixels:
                    w.create_text(6,y+16,anchor='w',text=label+' · outside movie',fill='#ffc759',tags=tag)
                else:
                    w.create_rectangle(x,y+1,end,y+32,fill=color,outline='#40ffff' if c is self.active else '#a0c3d9',width=2,tags=tag)
                    width=int(end-x)
                    flags=' '.join(k.upper() for k in MIX_FLAGS if c.get(k))
                    left=max(x,self.origin*pixels)
                    if kind in SOUNDS:
                        # Each waveform pixel represents the same time as the ruler above.
                        # Tile long bands so zoom never stretches or truncates the waveform.
                        first=max(0,int((left-x)//1024)*1024)
                        for offset in range(first,min(width,first+w.winfo_width()+1024),1024):
                            size=min(1024,width-offset)
                            key=(c['path'],c['trim']+offset/self.scale,size/self.scale,size)
                            if self.images.get(key):
                                w.create_image(x+offset,y+21,anchor='w',image=self.images[key],tags=tag)
                            elif key not in self.images and not self.pending:
                                self.pending.add(key)
                                threading.Thread(target=self.wave,args=(key,),daemon=True).start()
                        level=y+29-min(18,12*math.sqrt(c['gain']))
                        f1=x+c['fade_in']*self.scale
                        f2=x+(c['duration']-c['fade_out'])*self.scale
                        w.create_line(x,y+31,f1,level,f2,level,x+c['duration']*self.scale,y+31,fill='#ffcb60',width=2,tags=tag)
                        label=f"{kind}  {c['gain']:.0%}  "+('DUCK  ' if c['duck'] else '')+Path(c['path']).name
                    right=min(end,(self.origin+1/self.zoom)*pixels)
                    room=right-left
                    if kind in MIXABLE and room>235:
                        for j,(key,title,colour) in enumerate(zip(MIX_FLAGS,('Mute','Solo','Lock'),('#fa9785','#ffcb60','#82ebeb'))):
                            bx=right-151+j*47
                            tags=(tag,'switch_'+key)
                            on=c.get(key,False)
                            w.create_rectangle(bx,y+4,bx+44,y+29,fill=colour if on else '#172634',outline=colour if on else '#7892a7',tags=tags)
                            w.create_text(bx+22,y+16,text=title,font=('Segoe UI',9,'bold'),fill='#101820' if on else '#eef8ff',tags=tags)
                        room-=154
                    if room>48:
                        from tkinter import font
                        face=font.nametofont('TkDefaultFont')
                        caption=(flags+'  '+label).strip()
                        while caption and face.measure(caption)>room-16:caption=caption[:-1]
                        if caption:
                            cy=y+9 if kind in SOUNDS else y+16
                            w.create_rectangle(left+4,cy-8,left+10+face.measure(caption),cy+8,fill='#142436',outline='',tags=tag)
                            w.create_text(left+6,cy,anchor='w',text=caption,fill='#ffcb60' if flags else 'white',tags=tag)
                    mk.diamonds(w,c,x,self.scale*c['duration'],y+30,tag)
                    if kind==titles.KIND:
                        for key in c['keys'][1:-1]:
                            px=x+self.scale*c['duration']*key[0]/100
                            if px<end:w.create_polygon(px,y+21,px+4,y+25,px,y+29,px-4,y+25,fill='#ffdf87',tags=tag)
                    w.create_line(x+2,y+4,x+2,y+28,width=3,fill="#75ebff",tags=tag)
                    w.create_line(end-2,y+4,end-2,y+28,width=3,fill='#ffd572',tags=tag)
                y+=34
            if ends:y=base+34*len(ends)
        self.marker()
        w.configure(height=min(104,y),scrollregion=(0,0,pixels,y),yscrollincrement=34)
        w.xview_moveto(self.origin)
        w.bind('<MouseWheel>',lambda e:w.yview_scroll(-1 if e.delta>0 else 1,'units'))

    def hit(self):
        for tag in self.canvas.gettags('current'):
            if tag.startswith('layer'):return int(tag[5:])

    def open(self,event):
        if any(t.startswith('switch_') for t in self.canvas.gettags('current')):return self.begin(event)
        self.drag=None
        self.edit(self.hit())

    def marker(self):
        w=self.canvas
        w.delete('needle')
        if self.layers and length(self.rows) and hasattr(self,'scale'):
            try:x=self.point()*self.scale
            except (ValueError,IndexError,tk.TclError):return
            w.create_line(x,0,x,34*len(self.layers),fill='#d6ff54',width=2,state='disabled',tags='needle')

    def cancel(self):
        self.drag=None
        self.draw()

    def choose(self):
        i=self.hit()
        self.drag=None
        self.active=self.layers[i] if i is not None else None
        self.canvas.focus_set()
        self.draw()
        return i

    def menu(self,e):
        i=self.choose()
        if i is None:return
        m=tk.Menu(self.canvas,tearoff=False)
        if self.active['kind'] in MIXABLE:
            for flag,title in [('mute','Mute'),('solo','Solo for playback and export'),('locked','Lock layer')]:
                m.add_checkbutton(label=title,variable=self.switch(m,flag),command=lambda f=flag:self.toggle(f),
                                  state='disabled' if self.active.get('locked') and flag!='locked' else 'normal')
            if self.active['kind'] in SOUNDS:
                m.add_checkbutton(label='Duck during narration',variable=self.switch(m,'duck'),command=lambda:self.toggle('duck'),
                                  state='disabled' if self.active.get('locked') else 'normal')
            m.add_separator()
        if self.active['kind']=='B-roll' and hasattr(self,'look'):
            m.add_command(label='Looks…',state='disabled' if self.active.get('locked') else 'normal',command=lambda:self.look(i))
        if self.active['kind'] in VISUAL and hasattr(self,'motion'):
            m.add_command(label='Motion…',state='disabled' if self.active.get('locked') else 'normal',command=lambda:self.motion(i))
        m.add_command(label='Layer settings…',command=lambda:self.edit(i))
        m.add_command(label='Split at playhead',state='disabled' if self.active['kind'] in (tutorial.KIND,captions.KIND) else 'normal',command=lambda:self.action('split'))
        m.add_command(label='Duplicate after layer',command=lambda:self.action('copy'))
        m.add_command(label='Remove layer',command=lambda:self.action('remove'))
        m.add_separator()
        m.add_checkbutton(label='Snap while dragging',variable=self.snap)
        try:m.tk_popup(e.x_root,e.y_root)
        finally:
            m.grab_release()
            m.destroy()

    def switch(self,menu,key):
        # Keep the Tcl check state alive for the lifetime of this menu.
        var=tk.BooleanVar(menu,bool(self.active.get(key)))
        setattr(menu,'flag_'+key,var)
        return var

    def toggle(self,key):
        if self.active.get('locked') and key!='locked':
            self.status.set('Unlock this band before changing its mix.')
            return
        self.apply([dict(self.active,**{key:not self.active.get(key)})],unlock=key=='locked')

    def apply(self,items,unlock=False):
        if self.active.get('locked') and not unlock:
            self.status.set('Layer locked. Right-click and clear Lock layer first.')
            return
        i=next((j for j,c in enumerate(self.layers) if c is self.active),None)
        if i is None:return
        checked=[make(**c) for c in items]
        self.layers[i:i+1]=checked
        self.active=checked[-1] if checked else None
        self.refresh(self.selected())
        self.canvas.focus_set()

    def action(self,op,delta=0):
        c=self.active
        if c is None:return
        try:
            if op=='remove':self.apply([])
            elif op=='split':self.apply(divide(c,self.point()))
            elif op=='copy':
                at=c['at']+c['duration']
                if at>=length(self.rows):raise ValueError('No space after this layer. Move or shorten it first.')
                self.apply([c,adjust(c,'move',at)])
            else:self.apply([adjust(c,'move',c['at']+delta)])
        except (ValueError,OSError,RuntimeError) as exc:self.status.set(str(exc))
        return 'break'

    def begin(self,e):
        switch=next((t[7:] for t in self.canvas.gettags('current') if t.startswith('switch_')),None)
        if self.choose() is None or not length(self.rows):return
        if switch:
            self.toggle(switch)
            return
        c=self.active
        if c.get('locked'):
            self.status.set('Layer locked. Right-click to unlock.')
            return
        a=c['at']*self.scale
        b=min(length(self.rows),c['at']+c['duration'])*self.scale
        margin=min(7,max(0,(b-a)/4))
        side='left' if abs(a-self.canvas.canvasx(e.x))<=margin else 'right' if abs(b-self.canvas.canvasx(e.x))<=margin else 'move'
        if c['kind'] in SOUNDS:
            if e.state&1 and side!='move':side='fade_in' if side=='left' else 'fade_out'
            elif e.state&8 or e.state&0x20000:side='gain'
        self.start_y=e.y
        self.drag=(side,e.x)
        if c['kind'] in SOUNDS:
            self.status.set('Alt-drag vertically for volume · Shift-drag an edge for fades · Right-click for mute, solo, lock and ducking')
            return
        self.status.set('Drag either edge to trim · Right-click for split and more · Arrow keys nudge · Esc cancels')

    def proposal(self,e):
        side,x=self.drag
        c=self.active
        if side=='gain':
            return dict(c,gain=round(max(0,min(4,c['gain']+(self.start_y-e.y)/100)),2))
        if side in ('fade_in','fade_out'):
            other='fade_out' if side=='fade_in' else 'fade_in'
            seconds=(e.x-x)/self.scale
            if side=='fade_out':seconds=c['duration']-seconds
            return dict(c,**{side:max(0,min(c['duration']-c[other],seconds))})
        end=c['at']+c['duration']
        base=min(length(self.rows),end) if side=='right' else c['at']
        at=base+(e.x-x)/self.scale
        if self.snap.get() and not e.state&4:
            marks=[0,self.point()]
            cut=0
            for row in self.rows:
                cut+=row['end']-row['start']
                marks.append(cut)
            for other in self.layers:
                if other is not c:marks.extend([other['at'],other['at']+other['duration']])
            if side=='move':marks+= [v-c['duration'] for v in marks]
            nearest=min(marks,key=lambda v:abs(v-at))
            if abs(nearest-at)*self.scale<=7:at=nearest
        return adjust(c,side,at)

    def move(self,e):
        if not self.drag:return
        c=self.proposal(e)
        side=self.drag[0]
        if side in ('gain','fade_in','fade_out'):
            self.status.set(f"Volume {c['gain']:.0%}    Fade in {c['fade_in']:.2f} s    Fade out {c['fade_out']:.2f} s    ·    Release to apply or Esc to cancel")
            return
        a,b=c['at'],c['at']+c['duration']
        self.canvas.delete('guide')
        for t in (a,b):
            self.canvas.create_line(t*self.scale,0,t*self.scale,34*len(self.layers),fill='#67ffff',dash=(4,2),tags='guide')
        self.status.set(f'{a:.3f} – {b:.3f} s   ·   {b-a:.3f} s long   ·   Ctrl bypasses snap   ·   Esc cancels')

    def finish(self,e):
        if not self.drag:return
        try:
            distance=abs(e.y-self.start_y) if self.drag[0]=='gain' else abs(e.x-self.drag[1])
            if distance>=3:
                item=self.proposal(e)
                if any(item[k]!=self.active[k] for k in ('at','duration','gain','fade_in','fade_out') if k in item):self.apply([item])
        except (ValueError,OSError,RuntimeError) as exc:self.status.set(str(exc))
        finally:self.cancel()


def adjust(source,side,time):
    c=source.copy()
    c.pop('binding',None)
    old=c['duration']
    minimum=.1 if c['kind'] in (tutorial.KIND,titles.KIND,captions.KIND) else min(.04,old)
    if side=='move':c['at']=max(0,time)
    elif side=='left':
        delta=max(-c['at'],-c.get('trim',86400),min(old-minimum,time-c['at']))
        c['at']+=delta
        c['duration']-=delta
        if 'trim' in c:c['trim']+=delta
    else:c['duration']=max(minimum,time-c['at'])
    if c['kind']==tutorial.KIND and old!=c['duration']:
        for key in ('travel','click_at'):c[key]*=c['duration']/old
    return c


def divide(c,at):
    offset=at-c['at']
    if c['kind']==tutorial.KIND or min(offset,c['duration']-offset)<.04:
        raise ValueError('Place the playhead inside a media layer with at least 0.04 seconds on each side.')
    if c['kind']==captions.KIND:raise ValueError('Use Captions to shorten the cue and add another.')
    if c['kind']==titles.KIND:return titles.split(c,at)
    if offset<c.get('fade_in',0) or c['duration']-offset<c.get('fade_out',0):
        raise ValueError('Move the split outside the fade or shorten the fade first.')
    a,b=adjust(c,'right',at),adjust(c,'left',at)
    mk.split(c,a,b,offset/c['duration'])
    if c['kind'] in SOUNDS:a['fade_out']=b['fade_in']=0.
    return [a,b]
