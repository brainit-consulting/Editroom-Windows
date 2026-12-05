"""Opt-in GitHub release checks. Only open the official release page on request."""
from storage import settings_root
import json,os,queue,re,threading,time,urllib.request,webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk

REPO='brainit-consulting/reelchisel'
def version(value):
    if not re.fullmatch(r'v?\d+\.\d+\.\d+',value):return ()
    return tuple(map(int,value.lstrip('v').split('.')))

def newest(items,current,preview):
    return max((r for r in items if not r['draft'] and (preview or not r['prerelease'])
                and version(r['tag_name'])>version(current)),key=lambda r:version(r['tag_name']),default=None)

class Checker:
    def __init__(self,root,current,status):
        self.root,self.current,self.status=root,current,status
        self.path=settings_root()/'updates.json'
        try:self.options=json.loads(self.path.read_text())
        except (OSError,ValueError):self.options={}
        self.window=None;self.queue=queue.Queue();self.busy=False
        if self.options.get('auto') and time.time()>self.options.get('later',0):root.after(1800,lambda:self.check(False))

    def save(self,**values):
        self.options.update(values);self.path.parent.mkdir(parents=True,exist_ok=True)
        self.path.write_text(json.dumps(self.options))

    def show(self,result=None):
        if self.window and self.window.winfo_exists():self.window.destroy()
        self.window=w=tk.Toplevel(self.root);w.title('ReelChisel updates')
        f=ttk.Frame(w,padding=18);f.pack(fill='both',expand=True)
        ttk.Label(f,text='Installed version '+self.current,font=('Segoe UI',14,'bold')).pack(anchor='w')
        for key,label,default in [('auto','Check GitHub when ReelChisel starts',False),('preview','Include early previews',False)]:
            v=tk.BooleanVar(w,value=self.options.get(key,default))
            ttk.Checkbutton(f,text=label,variable=v,command=lambda k=key,x=v:self.save(**{k:x.get()})).pack(anchor='w')
        ttk.Button(f,text='Check for updates',command=self.check).pack(anchor='w',pady=8)
        if isinstance(result,dict):
            tag=result['tag_name']
            ttk.Label(f,text='Available '+tag).pack(anchor='w')
            notes=tk.Text(f,width=66,height=13,wrap='word')
            notes.insert('1.0',result.get('body') or 'See the release page for details.')
            notes.configure(state='disabled');notes.pack(fill='both',expand=True)
            ttk.Label(f,text='Save your work before installing. Compare the installer SHA-256 with the published checksum.',wraplength=510).pack()
            buttons=ttk.Frame(f);buttons.pack()
            for label,cmd in [('Get update',lambda:webbrowser.open(f'https://github.com/{REPO}/releases/tag/{tag}')),('Remind me later',lambda:self.defer(w,later=time.time()+86400)),('Skip this version',lambda:self.defer(w,skip=tag))]:
                ttk.Button(buttons,text=label,command=cmd).pack(side='left')
        elif result:ttk.Label(f,text=result,wraplength=400).pack()
        ttk.Button(f,text='Close',command=w.destroy).pack(anchor='e')

    def defer(self,w,**values):
        self.save(**values);w.destroy()

    def check(self,manual=True):
        if self.busy:return
        self.busy=True
        preview=self.options.get('preview',False)
        if manual:self.show('Checking GitHub…')
        def fetch():
            try:
                with urllib.request.urlopen('https://api.github.com/repos/'+REPO+'/releases?per_page=100',timeout=10) as response:
                    result=newest(json.load(response),self.current,preview) or 'No newer matching release found.'
            except Exception:result='Could not check GitHub. You can keep editing offline and try again later.'
            self.queue.put(result)
        def poll():
            if self.queue.empty() or self.root.grab_current():
                self.root.after(250,poll);return
            self.busy=False;result=self.queue.get()
            if manual or isinstance(result,dict) and result['tag_name']!=self.options.get('skip'):self.show(result)
        threading.Thread(target=fetch,daemon=True).start();poll()
