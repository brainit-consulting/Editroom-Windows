"""Review local suggestions before changing the timeline."""
import json,queue,threading,subprocess as sp,tkinter as tk
from tkinter import ttk,messagebox as mb,filedialog as fd
from pathlib import Path
from copy import deepcopy
import roughcuts as cuts,word_timing

def show(agent,options=None):
    if not agent.rows:raise ValueError('Add recordings to the timeline first.')
    rows=deepcopy(agent.rows)
    w=tk.Toplevel(agent.root);w.title('Rough cut · ReelChisel');w.transient(agent.root)
    w.geometry('840x620');w.minsize(800,520);w.grab_set()
    items=[];events=queue.Queue();busy=False;preview=None
    opts=dict(mode='markers',before=5,after=3,target=0,threshold=-38,pause=.8)
    opts.update(options or {})
    def bar():
        f=ttk.Frame(w,padding=(10,4));f.pack(fill='x');return f
    def button(f,text,fn):
        b=ttk.Button(f,text=text,command=fn);b.pack(side='left',padx=2);return b
    def error(ex):mb.showerror('Rough cut',str(ex),parent=w)
    def field(f,name,value):
        ttk.Label(f,text=name).pack(side='left',padx=3)
        v=tk.StringVar(value=str(value));ttk.Entry(f,width=13 if name in ('Start (s)','End (s)') else 7,textvariable=v).pack(side='left');return v
    f=bar();ttk.Label(f,text='Build from').pack(side='left')
    modes={'Highlights':'markers','Remove quiet pauses':'sound','Highlights minus pauses':'both'}
    mode=ttk.Combobox(f,state='readonly',values=list(modes),width=24)
    mode.set(next(k for k,v in modes.items() if v==opts['mode']));mode.pack(side='left',padx=6)
    before=field(f,'Before (s)',opts['before']);after=field(f,'After (s)',opts['after'])
    target=field(f,'Limit (s, 0 = all)',opts['target'])
    f=bar();threshold=field(f,'Quiet below (dB)',opts['threshold']);pause=field(f,'Minimum pause (s)',opts['pause'])
    status=tk.StringVar(value='Choose a method and select Suggest. Times refer to the original files.')
    ttk.Label(bar(),textvariable=status,wraplength=650).pack(anchor='w')
    bottom=ttk.Frame(w,padding=8);bottom.pack(side='bottom',fill='x')
    note=ttk.Label(w,text='This makes straight cuts. Original files stay intact. Save a new project to keep your current edit.',wraplength=650)
    note.pack(side='bottom',anchor='w',padx=12)
    transcript=tk.Text(w,height=4,wrap='word');transcript.pack(side='bottom',fill='x',padx=12,pady=4)
    actions=ttk.Frame(w,padding=6);actions.pack(side='bottom',fill='x')
    edit=ttk.Frame(w,padding=6);edit.pack(side='bottom',fill='x')
    a=field(edit,'Start (s)','');b=field(edit,'End (s)','')
    table=ttk.Treeview(w,columns=('keep','clip','start','end','length'),show='headings',selectmode='browse')
    for name,title,width in zip(table['columns'],('Keep','Source clip','Start','End','Seconds'),(55,270,90,90,90)):
        table.heading(name,text=title);table.column(name,width=width,minwidth=45)
    scroll=ttk.Scrollbar(w,command=table.yview);scroll.pack(side='right',fill='y')
    table.configure(yscrollcommand=scroll.set);table.pack(fill='both',expand=True,padx=10)
    def selected():
        return int(table.selection()[0]) if table.selection() else None
    def settext(text):
        transcript.delete('1.0','end');transcript.insert('end',text)
    source=ttk.Combobox(actions,state='readonly',width=22,values=[f"{i+1} · {Path(c['path']).name}" for i,c in enumerate(rows)])
    source.current(0)
    def display_words(*_):
        c=rows[source.current()]
        words=agent.cut_words.get((c['path'],c['start'],c['end']),[])
        settext(' '.join(f'{t:.2f} {word}' for word,t in words) or 'Optional local English transcription. Choose a source clip and select Transcribe clip.')
    source.bind('<<ComboboxSelected>>',display_words)
    display_words()
    def select(*_):
        i=selected()
        if i is None:return
        item=items[i];a.set(f"{item['start']:.6f}");b.set(f"{item['end']:.6f}")
        source.current(item['index']);display_words()
    def draw(i=0):
        table.delete(*table.get_children())
        total=0;count=0
        for n,item in enumerate(items):
            length=item['end']-item['start']
            if item['keep']:total+=length;count+=1
            j=item['index']
            table.insert('','end',iid=str(n),values=('Yes' if item['keep'] else 'Skip',
                f"{j+1} · {Path(rows[j]['path']).name}",f"{item['start']:.3f}",f"{item['end']:.3f}",f'{length:.3f}'))
        if items:table.selection_set(str(i));table.see(str(i));select()
        status.set(f'{count} of {len(items)} ranges kept · {total:.2f} seconds. Use Update times after typing.')
    table.bind('<<TreeviewSelect>>',select)
    def toggle(*_):
        i=selected()
        if i is not None:items[i]['keep']=not items[i]['keep'];draw(i)
    table.bind('<Double-1>',toggle);table.bind('<space>',toggle)
    def update():
        i=selected()
        if i is None:return
        try:
            c=rows[items[i]['index']]
            lo=cuts.number(a.get(),c['start']-.000001,c['end']);hi=cuts.number(b.get(),c['start'],c['end']+.000001)
            if hi-lo<.08:raise ValueError('Keep at least 0.08 seconds.')
            items[i].update(start=max(lo,c['start']),end=min(hi,c['end']));draw(i)
        except ValueError as ex:error(ex)
    def stop():
        nonlocal preview
        if preview and preview.poll() is None:preview.terminate()
        preview=None
    def play():
        nonlocal preview
        i=selected()
        if i is None:return
        item=items[i];stop()
        try:preview=sp.Popen(['ffplay','-autoexit','-ss',str(item['start']),'-t',str(item['end']-item['start']),rows[item['index']]['path']],creationflags=sp.CREATE_NO_WINDOW)
        except OSError as ex:error(ex)
    def job(fn):
        nonlocal busy
        if busy:return
        busy=True;status.set('Analysing locally… You can close this window to discard the result.')
        def run():
            try:events.put(fn())
            except Exception as ex:events.put(ex)
        threading.Thread(target=run,daemon=True).start()
    def poll():
        nonlocal busy
        if not events.empty():
            busy=False;result=events.get()
            if isinstance(result,Exception):status.set('Analysis failed. Previous suggestions are unchanged.');error(result)
            elif isinstance(result,tuple):
                key,words=result;agent.cut_words[key]=words;display_words();status.set('Local transcript ready. Choose Save words to export source times.')
            else:items[:]=result;draw()
        if w.winfo_exists():w.after(120,poll)
    def suggest():
        if items and not mb.askyesno('Replace suggestions?','Discard current range choices and suggest again?',parent=w):return
        args=(modes[mode.get()],before.get(),after.get(),target.get(),threshold.get(),pause.get())
        job(lambda:cuts.suggest(rows,*args))
    def save_words():
        c=rows[source.current()]
        words=agent.cut_words.get((c['path'],c['start'],c['end']))
        if not words:return error('Transcribe this clip first.')
        path=fd.asksaveasfilename(parent=w,title='Save timed words',defaultextension='.txt',filetypes=[('Text','*.txt')])
        if path:
            try:
                with open(path,'x',encoding='utf8') as f:
                    for word,t in words:f.write(f'{t:.3f}\t{word}\n')
            except OSError as ex:error(ex)
    def transcribe():
        c=rows[source.current()]
        if not c.get('audio'):return error('This clip has no audio track.')
        key=(c['path'],c['start'],c['end'])
        job(lambda:(key,[(word,t) for word,t in word_timing.recognize(c['path']) if c['start']<=t<c['end']]))
    def close():
        import gc
        stop();w.destroy()
        agent.root.after_idle(gc.collect)
    def finish(save):
        i=selected()
        if i is not None and (a.get()!=f"{items[i]['start']:.6f}" or b.get()!=f"{items[i]['end']:.6f}"):
            return error('Choose Update times before saving or applying.')
        if busy:return error('Wait for analysis to finish.')
        try:
            clips=cuts.assemble(rows,items)
            if save:
                path=fd.asksaveasfilename(parent=w,title='Save a separate rough cut',defaultextension='.json',filetypes=[('ReelChisel project','*.json')])
                if not path:return
                with open(path,'x',encoding='utf8') as file:json.dump(clips,file,indent=2)
                agent.status.set('Open the new rough cut from '+path)
            else:
                if agent.rows!=rows:raise ValueError('Timeline changed. Reopen Rough cut.')
                if agent.voices or agent.layers:raise ValueError('Use Save new project to protect existing narration and layers.')
                if not mb.askyesno('Apply rough cut?',f'Replace the timeline with {len(clips)} straight cuts? Undo restores the previous edit.',parent=w):return
                agent.rows[:]=clips;agent.refresh(0)
            close()
        except Exception as ex:error(ex)
    button(f,'Suggest',suggest)
    button(edit,'Update times',update);button(edit,'Keep / skip',toggle)
    button(actions,'Play range',play);button(actions,'Stop playback',stop);source.pack(side='left',padx=4);button(actions,'Transcribe clip',transcribe);button(actions,'Save words',save_words)
    button(bottom,'Save new project',lambda:finish(True));button(bottom,'Apply to timeline',lambda:finish(False));button(bottom,'Cancel',close)
    w.protocol('WM_DELETE_WINDOW',close);poll()
    if options:w.after_idle(suggest)
    return w
