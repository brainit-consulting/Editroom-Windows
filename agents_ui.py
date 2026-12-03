import hashlib,json,os,shutil,subprocess,sys,time
from pathlib import Path
import tkinter as tk
from tkinter import messagebox as mb
import bridge

def describe(rows,voices=()):
    digest=hashlib.sha256(json.dumps([rows,voices],sort_keys=True).encode()).hexdigest()
    clips=[]
    for i,c in enumerate(rows,1):
        item={k:c[k] for k in ('start','end','volume','audio','grade','fade_in','fade_out') if k in c}
        clips.append(dict(item,clip=i,name=Path(c['path']).name))
    return dict(revision=digest,clips=clips,narration=[
        {k:c[k] for k in ('at','duration','gain','bed','voice') if k in c} for c in voices])

def propose(rows,edits):
    if not 1<=len(edits)<=40:raise ValueError('Use 1 to 40 edits')
    out=[c.copy() for c in rows]
    for op in edits:
        i=op['clip']-1
        if not 0<=i<len(out):raise ValueError('Unknown clip')
        c=out[i]
        action=op['action']
        if action=='remove':out.pop(i)
        elif action=='duplicate':out.insert(i+1,c.copy())
        elif action=='move':
            j=op['destination']-1
            if not 0<=j<len(out):raise ValueError('Invalid destination')
            out.insert(j,out.pop(i))
        elif action=='split':
            at=op['at']
            if not c['start']<at<c['end']:raise ValueError('Split inside the clip')
            out[i:i+1]=[dict(c,end=at),dict(c,start=at)]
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
        text.insert('end',f"{n}. {op['action'].title()} clip {op['clip']}   {args}\n\n")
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
        return [str(Path(sys.executable).parent/'agent'/'EditroomAgent.exe')]
    return [str(Path(sys.executable).with_name('python.exe')),str(Path(__file__).with_name('agent_server.py'))]

def register(client):
    cmd=command()
    if client=='Claude Desktop':
        path=Path(os.environ['APPDATA'])/'Claude'/'claude_desktop_config.json'
        path.parent.mkdir(parents=True,exist_ok=True)
        data=json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}
        servers=data.setdefault('mcpServers',{})
        entry=dict(command=cmd[0],args=cmd[1:])
        if servers.get('editroom')==entry:return
        if 'editroom' in servers:raise ValueError('Existing editroom entry differs. Review it in Claude Desktop settings.')
        if path.exists():shutil.copy2(path,path.with_suffix('.json.'+str(time.time_ns())+'.bak'))
        servers['editroom']=entry
        temp=path.with_suffix('.tmp-'+str(time.time_ns()))
        temp.write_text(json.dumps(data,indent=2),encoding='utf-8')
        temp.replace(path)
        return
    name='codex' if client=='Codex' else 'claude'
    exe=shutil.which(name)
    if not exe:raise ValueError('Install the '+name+' CLI and restart Editroom.')
    args=[exe,'mcp','add']
    if name=='claude':args+=['--scope','user']
    result=subprocess.run(args+['editroom','--',*cmd],capture_output=True,text=True,timeout=30,creationflags=subprocess.CREATE_NO_WINDOW)
    if result.returncode:raise ValueError(result.stderr or 'Registration failed. Check existing MCP settings.')

class Agents:
    def __init__(self,root,rows,refresh,status):
        self.root,self.rows,self.refresh,self.status=root,rows,refresh,status
        self.token=self.http=self.timer=None
        self.label=tk.StringVar(value='Agents · Off')
        root.bind('<Destroy>',lambda e:self.stop() if e.widget is root else None,add='+')

    def stop(self):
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
        current=describe(self.rows,self.voices)
        if action=='inspect':return current
        if action=='narrate':
            if current['revision']!=params['revision']:raise ValueError('Inspect the timeline again')
            if not mb.askyesno('Narration proposal','Open this draft in Narration Studio? Review it before generating speech.\n\n'+params['text'][:350],parent=self.root):return {'error':'Declined'}
            if time.time()>deadline:raise ValueError('Request expired')
            self.studio.open(params)
            return {'status':'Draft opened. The user must generate and place the take in Studio.'}
        if action!='edit' or current['revision']!=params['revision']:raise ValueError('Inspect the timeline again')
        changes=propose(self.rows,params['edits'])
        if not approve(self.root,params['edits']):return {'error':'Declined'}
        if time.time()>deadline or current!=describe(self.rows,self.voices) or not self.token:raise ValueError('Expired or changed. Inspect again.')
        self.rows[:]=changes
        self.refresh()
        self.status.set('Agent edits applied. Undo reverses this batch. Save as to keep it.')
        return describe(self.rows,self.voices)

    def panel(self):
        w=tk.Toplevel(self.root)
        w.title('Bring your own agent')
        w.transient(self.root)
        tk.Label(w,textvariable=self.label,font=('Segoe UI',16,'bold')).pack(pady=10)
        tk.Label(w,justify='left',wraplength=530,text='Use your own signed-in client. Register once, restart the client, then enable access each editing session. Local clients can read clip names and edit settings while enabled. Review each proposed batch here. No account password or API key belongs in Editroom.').pack(padx=18)
        for name in ('Codex','Claude Desktop','Claude Code'):
            def connect(client=name):
                if mb.askyesno('Register Editroom?',f'Add Editroom to your {client} user settings?',parent=w):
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
