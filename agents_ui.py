import looks
import word_timing,base64,scenes,transitions,tracks,uuid
from tkinter import filedialog as fd
from copy import deepcopy
import hashlib,json,os,shutil,subprocess,sys,time
from pathlib import Path
import tkinter as tk
from tkinter import messagebox as mb
import bridge

def describe(rows,voices=(),layers=()):
    digest=hashlib.sha256(json.dumps([rows,voices,layers],sort_keys=True).encode()).hexdigest()
    clips=[]
    for i,c in enumerate(rows,1):
        item={k:c[k] for k in ('start','end','volume','audio','grade','fade_in','fade_out','transition','motion','look','transforms','curve','highlights') if k in c}
        clips.append(dict(item,clip=i,name=Path(c['path']).name,sequence_start=sum(r['end']-r['start'] for r in rows[:i-1])))
    return dict(revision=digest,clips=clips,layers=[dict({k:v for k,v in c.items() if k!="path"},layer=i,name=Path(c["path"]).name) for i,c in enumerate(layers,1)],narration=[
        dict({k:c[k] for k in ('at','duration','gain','bed','voice') if k in c},timed_words=len(c.get('words',[]))) for c in voices])

def propose(rows,edits,voices=None):
    if not 1<=len(edits)<=40:raise ValueError('Use 1 to 40 edits')
    out=[c.copy() for c in rows]
    for op in edits:
        i=op['clip']-1
        if not 0<=i<len(out):raise ValueError('Unknown clip')
        c=out[i]
        action=op['action']
        if action=='look':
            if 'look' not in op:raise ValueError('Supply look settings or an empty object to clear.')
            out[i]=looks.apply(c,op['look'])
        elif action=='animate':
            if op.get('transforms')==[]:
                c.pop('transforms',None);c.pop('curve',None)
            else:c.update(tracks.mk.validate(op.get('transforms'),op.get('curve','Linear')))
        elif action=='photo':
            if not tracks.image(c['path']):raise ValueError('Choose a photo clip')
            c.update(end=c['start']+op.get('seconds',c['end']-c['start']),motion=op.get('motion',c.get('motion','Still')))
            tracks.photo(c)
        elif action=='transition':
            if i+1==len(out):raise ValueError('Choose a clip with a following cut')
            value=transitions.spec(op.get('effect'),op.get('seconds',.6))
            if value:c['transition']=value
            else:c.pop('transition',None)
        elif action=='remove':out.pop(i)
        elif action=='duplicate':out.insert(i+1,c.copy())
        elif action=='move':
            j=op['destination']-1
            if not 0<=j<len(out):raise ValueError('Invalid destination')
            out.insert(j,out.pop(i))
        elif action=='split':
            at=op['at']
            if not c['start']<at<c['end']:raise ValueError('Split inside the clip')
            out[i:i+1]=scenes.split(c,at,voices or [])
        elif action=='trim':
            a,b=op.get('start',c['start']),op.get('end',c['end'])
            if not c['start']<=a<b<=c['end']:raise ValueError('Trim inside the existing cut')
            c.update(start=a,end=b)
        elif action=='volume':
            if not 0<=op['volume']<=10:raise ValueError('Volume must be 0 to 10')
            c['volume']=op['volume']
        elif action=='colour':
            grade=c.get('grade',{}).copy()
            for k,low,high in [('brightness',-1,1),('contrast',0,2),('saturation',0,3)]:
                if k in op:
                    if not low<=op[k]<=high:raise ValueError('Invalid '+k)
                    grade[k.title()]=op[k]
            c['grade']=grade
        elif action=='fades':
            for k in ('fade_in','fade_out'):
                if k in op:
                    if not 0<=op[k]<=3600:raise ValueError('Invalid fade')
                    c[k]=op[k]
        else:raise ValueError('Unknown edit')
    return out

def approve(root,edits):
    w=tk.Toplevel(root)
    w.title('Review agent edits')
    w.transient(root)
    tk.Label(w,text='Apply these edits in order? One Undo reverses the batch.').pack(padx=12,pady=10)
    text=tk.Text(w,width=65,height=14,wrap='word')
    text.pack(fill='both',expand=True)
    for n,op in enumerate(edits,1):
        args=', '.join(f'{k} = {v}' for k,v in op.items() if k not in ('action','clip'))
        unit='layer' if op.get('kind') in tracks.KINDS else 'clip'
        text.insert('end',f"{n}. {op['action'].title()} {unit} {op['clip']}   {args}\n\n")
    text.configure(state='disabled')
    accepted=[]
    def yes():
        accepted.append(True)
        w.destroy()
    tk.Button(w,text='Decline',command=w.destroy).pack(side='left',padx=14,pady=10)
    tk.Button(w,text='Apply edits',command=yes).pack(side='right',padx=14)
    w.grab_set()
    root.wait_window(w)
    return bool(accepted)

def command():
    if getattr(sys,'frozen',False):
        return [str(Path(sys.executable).parent/'agent'/'ReelChiselAgent.exe')]
    return [str(Path(sys.executable).with_name('python.exe')),str(Path(__file__).with_name('agent_server.py'))]

def register(client):
    cmd=command()
    if client=='Claude Desktop':
        path=Path(os.environ['APPDATA'])/'Claude'/'claude_desktop_config.json'
        path.parent.mkdir(parents=True,exist_ok=True)
        data=json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}
        servers=data.setdefault('mcpServers',{})
        entry=dict(command=cmd[0],args=cmd[1:])
        if servers.get('reelchisel')==entry:return
        if 'reelchisel' in servers:raise ValueError('Existing reelchisel entry differs. Review it in Claude Desktop settings.')
        if path.exists():shutil.copy2(path,path.with_suffix('.json.'+str(time.time_ns())+'.bak'))
        servers['reelchisel']=entry
        temp=path.with_suffix('.tmp-'+str(time.time_ns()))
        temp.write_text(json.dumps(data,indent=2),encoding='utf-8')
        temp.replace(path)
        return
    name='codex' if client=='Codex' else 'claude'
    exe=shutil.which(name)
    if not exe:raise ValueError('Install the '+name+' CLI and restart ReelChisel.')
    args=[exe,'mcp','add']
    if name=='claude':args+=['--scope','user']
    result=subprocess.run(args+['reelchisel','--',*cmd],capture_output=True,text=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:raise ValueError(result.stderr or 'Registration failed. Check existing MCP settings.')

class Agents:
    def __init__(self,root,rows,refresh,status):
        self.root,self.rows,self.refresh,self.status=root,rows,refresh,status
        self.cut_words={}
        self.assets={};self.layers=[];self.listening=set();self.analysis_errors=set()
        self.token=self.http=self.timer=None
        self.label=tk.StringVar(value='Agents · Off')
        root.bind('<Destroy>',lambda e:self.stop() if e.widget is root else None,add='+')

    def stop(self):
        self.assets.clear();self.analysis_errors.clear()
        if self.timer:self.root.after_cancel(self.timer)
        if self.http and self.http.poll() is None:self.http.terminate()
        if self.token:bridge.disable(self.token)
        self.token=self.http=self.timer=None
        self.label.set('Agents · Off')

    def start(self):
        if self.token:return
        self.token=bridge.enable()
        self.label.set('Agents · On')
        self.tick()

    def tick(self):
        self.timer=None
        if not self.token:return
        try:
            if not self.root.grab_current() and not bridge.poll(self.token,self.handle):
                self.stop()
                return
        finally:
            if self.token:self.timer=self.root.after(250,self.tick)

    def handle(self,action,params,deadline):
        current=describe(self.rows,self.voices,self.layers)
        if action=='inspect':return current
        if action in ('rough_cut','clip_transcript'):
            if params['revision']!=current['revision']:raise ValueError('Inspect the timeline again')
            if action=='rough_cut':
                import roughcut_ui
                roughcut_ui.show(self,params['options'])
                return dict(status='Rough cut review opened. No edits applied. Wait for the user to review, then inspect again.')
            n=params['clip']
            if not 1<=n<=len(self.rows):raise ValueError('Unknown clip')
            c=self.rows[n-1]
            words=self.cut_words.get((c['path'],c['start'],c['end']))
            if not words:return dict(status='In Rough cut, choose this clip and use Transcribe clip locally first.')
            if not params.get('share'):return dict(timed_words=len(words))
            if not mb.askyesno('Share clip transcript?',f'Send all {len(words)} words and source times from clip {n} to your connected assistant and its provider?',parent=self.root):return dict(error='Declined')
            if time.time()>deadline:return dict(error='Request expired')
            return dict(words=words)
        if action=='words':
            import queue,threading
            if params['revision']!=current['revision']:raise ValueError('Inspect the timeline again')
            n=params['narration']
            if not 1<=n<=len(self.voices):raise ValueError('Unknown narration take')
            v=self.voices[n-1];words=v.get('words',[])
            if words:
                if not params.get('share'):return dict(timed_words=len(words))
                if not mb.askyesno('Share narration words?',f'Send the complete transcript and word times of narration {n} to your assistant and its provider? No audio is shared.',parent=self.root):return {'error':'Declined'}
                if time.time()>deadline or not self.token:raise ValueError('Expired')
                return dict(words=words)
            key=v['take_id']
            if key in self.listening:return dict(status='pending')
            if key in self.analysis_errors:return dict(error='Local analysis failed. Check Voice setup, then retry in Tutorial > Word timing or restart session access.')
            if not mb.askyesno('Prepare word timing?',f'Analyse narration {n} locally with Faster Whisper and save the transcript in this project? Sharing words requires separate approval.',parent=self.root):return {'error':'Declined'}
            if time.time()>deadline or not self.token:raise ValueError('Expired')
            self.listening.add(key);token=self.token;path=v['path'];jobs=queue.Queue()
            def work():
                try:jobs.put(word_timing.recognize(path))
                except Exception as exc:jobs.put(exc)
            def finish():
                if jobs.empty() or self.root.grab_current():self.root.after(200,finish);return
                self.listening.discard(key);result=jobs.get()
                if token!=self.token or not any(t is v for t in self.voices) or v['path']!=path:return
                if isinstance(result,Exception):
                    self.analysis_errors.add(key)
                    mb.showerror('Word timing','Check Faster Whisper and the cached small.en model in Voice setup. '+str(result)[-350:],parent=self.root);return
                v['words']=result;self.refresh();self.status.set('Word timing ready. Save the project to keep it.')
            threading.Thread(target=work,daemon=True).start();self.root.after(200,finish)
            return dict(status='pending')
        if action=='choose_media':
            if not mb.askyesno('Choose media for assistant','Choose files to share by name, type and duration with your assistant? Its provider may receive this information. No paths or file contents are sent. You review placements separately.',parent=self.root):return {'error':'Declined'}
            paths=fd.askopenfilenames(parent=self.root,title='Choose media for this agent session')
            result=[];approved={}
            for path in paths:
                key=uuid.uuid4().hex
                if tracks.sound(path):
                    kind='audio';duration=tracks.narration.duration(path)
                else:
                    kind='photo' if tracks.image(path) else 'video';duration=self.clip(path)['end']
                approved[key]=path
                result.append(dict(asset=key,name=Path(path).name,kind=kind,seconds=duration))
            if time.time()>deadline or not self.token:raise ValueError('Request expired')
            self.assets.update(approved)
            return dict(media=result,revision=current['revision'])
        if action=='arrange':
            if current['revision']!=params['revision']:raise ValueError('Inspect the timeline again')
            rows=deepcopy(self.rows);layers=deepcopy(self.layers);review=[]
            if not 1<=len(params['items'])<=40:raise ValueError('Use 1 to 40 placements')
            for raw in params['items']:
                op=raw.copy();kind=op.pop('kind');key=op.pop('asset',None);n=op.pop('layer',None)
                if n is not None and not 1<=n<=len(layers):raise ValueError('Unknown layer')
                if n and layers[n-1].get('locked'):raise ValueError('Unlock this timeline layer before changing it.')
                path=self.assets.get(key) if key else layers[n-1]['path'] if n else None
                if kind=='Caption':
                    if key or (n and layers[n-1]['kind']!='Caption'):raise ValueError('Captions need no asset and can only replace captions.')
                    if not n and not {'text','duration'}<=op.keys():raise ValueError('Supply caption text and duration.')
                    path=''
                elif kind=='Title':
                    if key or (n and layers[n-1]['kind']!='Title'):raise ValueError('Titles need no asset and can only replace titles.')
                    if not n and not {'text','duration','keys'}<=op.keys():raise ValueError('Supply title text, duration and keys.')
                    path=''
                elif kind=='Tutorial':
                    if key or (n and layers[n-1]['kind']!='Tutorial'):raise ValueError('Tutorial needs no asset and can only replace a tutorial cue')
                    path=''
                elif not path:raise ValueError('Ask the user to choose media first')
                if kind=='Picture':
                    if n is not None:raise ValueError('Use edit_timeline for existing picture clips')
                    c=self.clip(path)
                    if 'look' in op:c=looks.apply(c,op.pop('look'))
                    if 'transforms' in op:c.update(tracks.mk.validate(op.pop('transforms'),op.pop('curve','Linear')))
                    if tracks.image(path):
                        c.update(end=op.pop('duration',5),motion=op.pop('motion','Still'));tracks.photo(c)
                    else:
                        start=op.pop('trim',0);end=start+op.pop('duration',c['end']-start)
                        if not 0<=start<end<=c['end']+.00001:raise ValueError('Invalid source range')
                        c.update(start=start,end=end)
                    if op:raise ValueError('Unsupported picture options')
                    rows.append(c)
                else:
                    base=layers[n-1].copy() if n else dict(at=0)
                    timing={k:op.pop(k) for k in ('narration','phrase','occurrence','nudge','follow') if k in op}
                    if timing and kind!='Tutorial':raise ValueError('Word timing requires a Tutorial cue.')
                    if 'at' in op:base.pop('binding',None)
                    if kind in tracks.VISUAL and op.get('transforms')==[]:
                        for field in ('transforms','curve'):
                            base.pop(field,None);op.pop(field,None)
                    c=tracks.captions.revise(base,**op) if n and kind=="Caption" else tracks.make(**dict(base,**op,path=path,kind=kind))
                    if timing:
                        index=timing.get('narration',0)
                        if 'at' in op or not 1<=index<=len(self.voices) or not timing.get('phrase'):
                            raise ValueError('Supply narration and phrase instead of at.')
                        v=self.voices[index-1]
                        binding=word_timing.link(v,timing['phrase'],timing.get('occurrence'),timing.get('nudge',0))
                        word_timing.align(c,v,binding,fit=True)
                        if not timing.get('follow',True):c.pop('binding')
                    elif c.get('binding'):
                        issues=word_timing.sync([c],self.voices)
                        if issues:raise ValueError(issues[0])
                    if n:layers[n-1]=c
                    else:layers.append(c)
                if kind=='Tutorial':
                    review.append(dict(action='Replace layer' if n else 'Add Tutorial',clip=n or len(layers),movie_click=round(c['at']+c['click_at'],4),**c))
                    continue
                review.append(dict(action='Replace layer' if n else 'Add '+kind,clip=n or (len(rows) if kind=="Picture" else len(layers)),**c))
            for c in layers:
                if c['kind']=='Tutorial' and c['at']+c['duration']>tracks.length(rows)+.00001:
                    raise ValueError('Keep tutorial cues inside the movie. Shorten duration if needed.')
            if not approve(self.root,review):return {'error':'Declined'}
            if time.time()>deadline or current!=describe(self.rows,self.voices,self.layers) or not self.token:raise ValueError('Expired or changed. Inspect again.')
            self.rows[:]=rows;self.layers[:]=layers;self.refresh()
            return describe(self.rows,self.voices,self.layers)
        if action in ('frames','scripts'):
            if current['revision']!=params['revision']:raise ValueError('Inspect the timeline again')
            if action=='scripts':
                lines=params['lines']
                if not lines or len({x['clip'] for x in lines})!=len(lines) or any(not 1<=x['clip']<=len(self.rows) for x in lines):
                    raise ValueError('Supply one line per selected clip')
                if not mb.askyesno('Review scene scripts',f'Open {len(lines)} proposed lines for review? No speech is generated until you choose Generate and fit.',parent=self.root):return {'error':'Declined'}
                if time.time()>deadline:raise ValueError('Request expired')
                self.scripts(lines)
                return {'status':'Script review opened. Wait for the user to generate or cancel and close the dialog.'}
            samples=params['samples']
            if not 1<=len(samples)<=8:raise ValueError('Request one to eight frames')
            details=[]
            for sample in samples:
                i=sample['clip']-1
                if not 0<=i<len(self.rows) or not 0<=sample['fraction']<1:raise ValueError('Invalid sample')
                details.append(f"Clip {i+1} · {Path(self.rows[i]['path']).name} · {sample['fraction']:.0%}")
            if not mb.askyesno('Share video frames?', 'Send these reduced source frames to the connected agent? Its provider may receive visible private content. No sound is included.\n\n'+'\n'.join(details),parent=self.root):return {'error':'Declined'}
            images=[]
            for sample in samples:
                c=self.rows[sample['clip']-1]
                at=0 if tracks.image(c['path']) else c['start']+sample['fraction']*(c['end']-c['start'])
                data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(at),'-i',c['path'],'-map','0:v:0','-frames:v','1','-vf','scale=480:270:force_original_aspect_ratio=decrease','-f','image2pipe','-c:v','mjpeg','pipe:1'],creationflags=subprocess.CREATE_NO_WINDOW,timeout=10)
                if not data:raise ValueError('No frame at that point. Try an earlier sample.')
                images.append(base64.b64encode(data).decode('ascii'))
            if time.time()>deadline:raise ValueError('Request expired')
            return {'images':images}
        if action=='narrate':
            if current['revision']!=params['revision']:raise ValueError('Inspect the timeline again')
            if not mb.askyesno('Narration proposal','Open this draft in Narration Studio? Review it before generating speech.\n\n'+params['text'][:350],parent=self.root):return {'error':'Declined'}
            if time.time()>deadline:raise ValueError('Request expired')
            self.studio.open(params)
            return {'status':'Draft opened. The user must generate and place the take in Studio.'}
        if action!='edit' or current['revision']!=params['revision']:raise ValueError('Inspect the timeline again')
        spoken=deepcopy(self.voices)
        changes=propose(self.rows,params['edits'],spoken)
        if not approve(self.root,params['edits']):return {'error':'Declined'}
        if time.time()>deadline or current!=describe(self.rows,self.voices,self.layers) or not self.token:raise ValueError('Expired or changed. Inspect again.')
        self.voices[:]=spoken
        self.rows[:]=changes
        self.refresh()
        self.status.set('Agent edits applied. Undo reverses this batch. Save as to keep it.')
        return describe(self.rows,self.voices,self.layers)

    def panel(self):
        w=tk.Toplevel(self.root)
        w.title('Bring your own agent')
        w.transient(self.root)
        tk.Label(w,textvariable=self.label,font=('Segoe UI',16,'bold')).pack(pady=10)
        tk.Label(w,justify='left',wraplength=530,text='Use your own signed-in client. Register once, restart the client, then enable access each editing session. Clients can read clip names and settings, including linked phrases, while enabled. Sharing source frames or a full timed transcript requires separate approval for each request. Review each proposed batch here. No account password or API key belongs in ReelChisel.').pack(padx=18)
        for name in ('Codex','Claude Desktop','Claude Code'):
            def connect(client=name):
                if mb.askyesno('Register ReelChisel?',f'Add ReelChisel to your {client} user settings?',parent=w):
                    register(client)
                    mb.showinfo('Registered','Restart '+client+' and enable session access.',parent=w)
            tk.Button(w,text='Register with '+name,command=connect).pack(fill='x',padx=20,pady=2)
        tk.Button(w,text='Enable session access',command=self.start).pack(fill='x',padx=20,pady=6)
        tk.Button(w,text='Disable access and stop HTTP',command=self.stop).pack(fill='x',padx=20)
        def http():
            if self.http and self.http.poll() is None:return
            self.start()
            self.http=subprocess.Popen(command()+['--http'],creationflags=subprocess.CREATE_NO_WINDOW)
            w.after(3500,lambda:mb.showinfo('Local MCP', 'Process started at http://127.0.0.1:8765/mcp. See Help for ChatGPT requirements.' if self.http and self.http.poll() is None else 'Could not start. Check port 8765 and MCP installation.',parent=w))
        tk.Button(w,text='Optional local HTTP for a private connector',command=http).pack(fill='x',padx=20,pady=6)
        tk.Button(w,text='Connection guide',command=lambda:self.guide.open(11)).pack(pady=8)
