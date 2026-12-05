"""Local captions. Word starts are fractions of the cue so resizing preserves alignment."""
import re, math, textwrap, tempfile, threading, queue
from pathlib import Path
import tkinter as tk
from tkinter import simpledialog, ttk, filedialog, messagebox, colorchooser
import titles, word_timing, narration
from tutorial import stamp

KIND='Caption'
STYLE=('font','size','colour','accent','panel','highlight','x','y')
def make(at,duration,text,marks=None,font='Segoe UI',size=64,colour='#FFFFFF',
         accent='#FFD24A',panel=True,highlight=False,x=50,y=86,kind=KIND,path=''):
    number=titles.number
    if not isinstance(text,str) or not text.strip() or len(text)>2000 or re.search(r'[{}\\\x00-\x09\x0b-\x1f]',text):
        raise ValueError('Enter plain caption text without tabs, braces or backslashes (maximum 2,000 characters).')
    text='\n'.join(' '.join(s.split()) for s in text.splitlines() if s.strip())
    if font not in titles.FONTS or type(panel)!=bool or type(highlight)!=bool:
        raise ValueError('Invalid caption style.')
    for value in (colour,accent):
        if not isinstance(value,str) or not re.fullmatch('#[0-9a-fA-F]{6}',value):
            raise ValueError('Choose a six-digit colour.')
    if marks is not None:
        if not isinstance(marks,list) or len(marks)!=len(text.split()):
            raise ValueError('Word count changed. Reset word timing or supply one start per word.')
        marks=[number(v,0,1,'Word start') for v in marks]
        if marks!=sorted(marks) or marks[-1]>=1:raise ValueError('Word starts must be ordered and inside the caption.')
    return dict(kind=KIND,path='',at=number(at,0,86400,'Start'),duration=number(duration,.01,86400,'Duration'),
                text=text,marks=marks,font=font,size=number(size,16,160,'Size'),colour=colour,accent=accent,
                panel=panel,highlight=highlight,x=number(x,0,100,'X'),y=number(y,0,100,'Y'))

def revise(c,**changes):
    if 'text' in changes and len(changes['text'].split())!=len(c['text'].split()):
        changes.setdefault('marks',None)
    return make(**dict(c,**changes))

def clock(t):
    m,ms=divmod(round(t*1000),60000)
    return f'{m//60:02}:{m%60:02}:{ms//1000:02},{ms%1000:03}'

def srt(cues):
    return ''.join(f"{i}\n{clock(c['at'])} --> {clock(c['at']+c['duration'])}\n{c['text']}\n\n"
                   for i,c in enumerate(sorted(cues,key=lambda c:c['at']),1))

def seconds(value):
    match=re.fullmatch(r'(\d+):([0-5]\d):([0-5]\d)[,.](\d{1,3})',value)
    if not match:raise ValueError('Invalid SRT time '+value)
    h,m,s,ms=match.groups()
    return int(h)*3600+int(m)*60+int(s)+int(ms.ljust(3))/1000

def parse(data):
    result=[]
    for i,block in enumerate(re.split(r'\n[ \t]*\n+',data.lstrip('\ufeff').replace('\r\n','\n').replace('\r','\n').strip()),1):
        lines=block.splitlines()
        if lines and lines[0].strip().isdigit():lines.pop(0)
        try:
            a,b=re.split(r'\s*-->\s*',lines.pop(0))
            start=seconds(a.strip())
            text=re.sub(r'</?(?:i|b|u|font)(?:\s[^>]*)?>','','\n'.join(lines),flags=re.I)
            result.append(make(start,seconds(b.split()[0])-start,text))
        except (ValueError,IndexError) as exc:raise ValueError(f'Check SRT block {i}. {exc}') from exc
    return result

def group(words,at,duration):
    tokens=[]
    for raw,t in words:
        for word in raw.split():
            if not 0<=t<duration:continue
            if tokens and re.fullmatch(r'[.,!?;:%…]+',word):tokens[-1][0]+=word
            else:tokens.append([word,t])
    if not tokens:raise ValueError('No timed speech found in this selection.')
    chunks=[]
    for word,t in tokens:
        if not chunks or (t>chunks[-1][0][1] and (t-chunks[-1][-1][1]>1 or t-chunks[-1][0][1]>=4 or
                sum(len(w)+1 for w,_ in chunks[-1])+len(word)>64 or chunks[-1][-1][0].endswith(('.','!','?')))):
            chunks.append([])
        chunks[-1].append((word,t))
    result=[]
    for i,chunk in enumerate(chunks):
        start=chunk[0][1]
        end=min(chunks[i+1][0][1] if i+1<len(chunks) else duration,max(start+.65,chunk[-1][1]+.65))
        if end-start<.01:continue
        text=textwrap.fill(' '.join(w for w,_ in chunk),34,break_long_words=False,break_on_hyphens=False)
        result.append(make(at+start,end-start,text,marks=[(t-start)/(end-start) for _,t in chunk]))
    if not result:raise ValueError('No usable speech intervals.')
    return result

def transcribe(source):
    path,start,duration,at,words=source
    if not words:
        with tempfile.TemporaryDirectory() as d:
            wav=Path(d)/'speech.wav'
            narration.execute(['ffmpeg','-v','error','-ss',str(start),'-i',path,'-t',str(duration),'-vn','-ac','1','-ar','16000',str(wav)],timeout=1800)
            words=word_timing.recognize(wav)
    return group(words,at,duration)

def bgr(value):return value[5:7]+value[3:5]+value[1:3]

def graph(source,layers,folder,instant=False):
    styles=[];events=[]
    for i,c in enumerate(layers):
        if c['kind']!=KIND:continue
        name=f'C{i}'
        styles.append(f"Style: {name},{c['font']},{c['size']},&H00{bgr(c['colour'])},&H00FFFFFF,&H00181008,&H80000000,-1,0,0,0,100,100,0,0,{3 if c['panel'] else 1},4,0,5,0,0,0,1\n")
        words=c['text'].split()
        marks=c['marks'] or [j/len(words) for j in range(len(words))]
        boundaries=[0]+marks+[1] if c['highlight'] else [0,1]
        for j,(a,b) in enumerate(zip(boundaries,boundaries[1:])):
            if instant and not a<=c['elapsed']/c['duration']<b:continue
            start,end=(0,2) if instant else (c['at']+a*c['duration'],c['at']+b*c['duration'])
            if stamp(start)==stamp(end):continue
            text=c['text']
            if j:
                parts=re.split(r'(\s+)',text)
                n=2*(j-1)
                parts[n]=r'{\1c&H'+bgr(c['accent'])+'&}'+parts[n]+r'{\1c&H'+bgr(c['colour'])+'&}'
                text=''.join(parts)
            text=text.replace('\n',r'\N')
            pos=rf"{{\pos({19.2*c['x']:.3f},{10.8*c['y']:.3f})}}"
            events.append(f'Dialogue: {i},{stamp(start)},{stamp(end)},{name},,0,0,0,,{pos}{text}\n')
    if not events:return [],source
    path=Path(folder).resolve()/'captions.ass'
    path.write_text(titles.HEADER.replace('[Events]',''.join(styles)+'[Events]')+''.join(events),encoding='utf8')
    escaped=path.as_posix().replace(':',r'\:').replace("'",r"'\\\''")
    return [f"{source}ass=filename='{escaped}'[captioned]"],'[captioned]'

def dialog(root,rows,voices,layers,position,selected,initial,commit,frame,help_text):
    import tracks
    w=tk.Toplevel(root)
    w.title('Captions')
    w.transient(root);w.grab_set()
    draft=[c.copy() for c in layers if c['kind']==KIND]
    index=[sum(c['kind']==KIND for c in layers[:initial]) if initial is not None else 0]
    sources={}
    at=0
    for i,c in enumerate(rows):
        d=c['end']-c['start']
        if c.get('audio'):sources[f'Clip {i+1} · {Path(c["path"]).name}']=(c['path'],c['start'],d,at,None)
        at+=d
    for i,c in enumerate(voices):
        sources[f'Narration {i+1} · {Path(c["path"]).name}']=(c['path'],0,c['duration'],c['at'],c.get('words'))
    for i,c in enumerate(layers):
        if c['kind'] in tracks.SOUNDS+('B-roll',):
            sources[f'{c["kind"]} {i+1} · {Path(c["path"]).name}']=(c['path'],c['trim'],c['duration'],c['at'],None)
    for prefix,label in [('Clip ','All picture clips with audio'),('Narration ','All narration takes')]:
        batch=[v for k,v in sources.items() if k.startswith(prefix)]
        if len(batch)>1:sources[label]=batch
    left=ttk.Frame(w,padding=10);left.grid(row=0,column=0,sticky='n')
    right=ttk.Frame(w,padding=10);right.grid(row=0,column=1,sticky='n')
    note=tk.StringVar(w)
    busy=[False];results=queue.Queue()
    def button(parent,label,fn):
        return ttk.Button(parent,text=label,command=fn)
    ttk.Label(left,text='Speech source',font=('Segoe UI',12,'bold')).pack(anchor='w')
    source=ttk.Combobox(left,values=list(sources),state='readonly',width=44)
    source.pack(fill='x')
    if sources:source.current(next((i for i,k in enumerate(sources) if k.startswith(f'Clip {selected+1} ')),0))
    box=tk.Listbox(left,width=48,height=12,exportselection=False)
    actions=ttk.Frame(left);actions.pack(fill='x')
    box.pack(fill='x',pady=6)
    scroll=ttk.Scrollbar(left,orient='horizontal',command=box.xview)
    box.configure(xscrollcommand=scroll.set);scroll.pack(fill='x')
    canvas=tk.Canvas(right,width=384,height=216,bg='#122131',highlightthickness=0,cursor='crosshair')
    canvas.pack()
    ttk.Label(right,text='Click to position. Release the slider to preview a word.').pack()
    slider=ttk.Scale(right,from_=0,to=1,value=.5);slider.pack(fill='x')
    text=tk.Text(right,width=41,height=3,wrap='word',undo=True);text.pack(fill='x',pady=4)
    form=ttk.Frame(right);form.pack()
    values={}
    for j,(key,label) in enumerate([('at','Start (s)'),('end','End (s)'),('x','X (%)'),('y','Y (%)'),('size','Size'),('font','Font')]):
        ttk.Label(form,text=label).grid(row=j//2,column=2*(j%2),sticky='w',padx=4)
        v=values[key]=tk.StringVar(w)
        ctl=ttk.Combobox(form,textvariable=v,values=titles.FONTS,state='readonly',width=12) if key=='font' else ttk.Entry(form,textvariable=v,width=13)
        ctl.grid(row=j//2,column=2*(j%2)+1,pady=2)
    switches=ttk.Frame(right);switches.pack()
    for key,label in [('panel','Dark background'),('highlight','Highlight current word')]:
        v=values[key]=tk.BooleanVar(w)
        ttk.Checkbutton(switches,text=label,variable=v).pack(side='left')
    colors=ttk.Frame(right);colors.pack()
    def pick(key):
        val=colorchooser.askcolor(values[key].get(),parent=w)[1]
        if val:values[key].set(val);preview()
    for key,label in [('colour','Text colour'),('accent','Highlight colour')]:
        values[key]=tk.StringVar(w,'#FFFFFF')
        button(colors,label,lambda k=key:pick(k)).pack(side='left')
    def read():
        if not draft:return None
        data={k:(float(v.get()) if k in ('at','end','x','y','size') else v.get()) for k,v in values.items()}
        data['duration']=data.pop('end')-data['at']
        return revise(draft[index[0]],text=text.get('1.0','end-1c'),**data)
    def store():
        try:
            if draft:draft[index[0]]=read()
            return True
        except ValueError as exc:note.set(str(exc));return False
    def preview(*_):
        canvas.delete('all')
        if not draft:return
        try:
            c=read()
            t=c['at']+slider.get()*max(0,c['duration']-.00001)
            canvas.image=tk.PhotoImage(data=frame(t,c),format='png')
            canvas.create_image(0,0,anchor='nw',image=canvas.image)
            timing='Timed words' if c['marks'] else 'Even spacing (estimated)'
            note.set(f'{t:.3f} s · {timing}. Save captions to apply the list to your movie.')
        except Exception as exc:note.set(str(exc))
    def place(e):
        values['x'].set(round(e.x/3.84,2));values['y'].set(round(e.y/2.16,2));preview()
    canvas.bind('<Button-1>',place)
    slider.bind('<ButtonRelease-1>',preview);slider.bind('<KeyRelease>',preview)
    def show(i):
        text.configure(state='normal');box.delete(0,'end');text.delete('1.0','end');canvas.delete('all')
        if not draft:
            text.configure(state='disabled')
            note.set('Choose a speech source, import an SRT or add a caption at the playhead.')
            return
        for c in draft:box.insert('end',f"{c['at']:.2f}–{c['at']+c['duration']:.2f}   {' '.join(c['text'].split())}")
        index[0]=i=max(0,min(i,len(draft)-1))
        box.selection_set(i);box.see(i)
        c=draft[i];text.insert('1.0',c['text'])
        for key,v in values.items():v.set(c['at']+c['duration'] if key=='end' else c[key])
        preview()
    def select(_):
        if box.curselection():
            i=box.curselection()[0]
            if store():show(i)
            else:box.selection_clear(0,'end');box.selection_set(index[0])
    box.bind('<<ListboxSelect>>',select)
    def append(items):
        if not store():return
        i=len(draft);draft.extend(items);show(i)
    def add():
        start=min(position,max(0,at-.1))
        append([make(start,max(.1,min(2,at-start)),'New caption')])
    def timing():
        if not draft or not store():return
        c=draft[index[0]]
        words=c['text'].split()
        marks=c['marks'] or [i/len(words) for i in range(len(words))]
        value=simpledialog.askstring('Word starts','Enter one start per word, in seconds from the caption start. Separate with spaces. Clear for even spacing.',
            initialvalue=' '.join(str(round(m*c['duration'],7)) for m in marks),parent=w)
        if value is None:return
        try:
            marks=[float(v)/c['duration'] for v in value.split()] or None
            draft[index[0]]=revise(c,marks=marks)
            show(index[0])
        except ValueError as exc:note.set(str(exc))
    def remove():
        if draft:draft.pop(index[0]);show(index[0])
    def style():
        if draft and store():
            c=draft[index[0]]
            for item in draft:item.update({k:c[k] for k in STYLE})
            show(index[0])
    def load():
        path=filedialog.askopenfilename(parent=w,filetypes=[('SubRip','*.srt')])
        if path:
            try:append(parse(Path(path).read_text(encoding='utf-8-sig')))
            except (ValueError,OSError) as exc:note.set(str(exc))
    def export():
        if not draft or not store():return
        path=filedialog.asksaveasfilename(parent=w,defaultextension='.srt',filetypes=[('SubRip','*.srt')])
        if path:
            try:Path(path).write_text(srt(draft),encoding='utf8');note.set('Saved plain text and cue times to '+path)
            except OSError as exc:note.set(str(exc))
    def poll():
        if results.empty():w.after(150,poll);return
        busy[0]=False
        result=results.get()
        if isinstance(result,Exception):note.set('Check the audio and offline model in Narration → Voice setup. '+str(result)[:180])
        else:
            if not store():
                messagebox.showwarning('Generated captions','Fix the current cue. Generated captions will be appended when it is valid.',parent=w)
                results.put(result)
                busy[0]=True
                def retry():
                    if store():poll()
                    else:w.after(500,retry)
                w.after(500,retry)
            else:append(result)
    def generate():
        if busy[0] or not store():return
        if source.get() not in sources:note.set('Choose a source with speech first.');return
        target=sources[source.get()]
        busy[0]=True;note.set('Preparing captions locally. Keep this window open.')
        def work():
            try:
                batch=target if isinstance(target,list) else [target]
                results.put([cue for item in batch for cue in transcribe(item)])
            except Exception as exc:results.put(exc)
        threading.Thread(target=work,daemon=True).start();w.after(150,poll)
    def save():
        if busy[0]:note.set('Wait for transcription or cancel to discard this draft.');return
        if not store():return
        ordered=sorted(draft,key=lambda c:c['at'])
        if any(a['at']+a['duration']>b['at']+.000001 for a,b in zip(ordered,ordered[1:])):
            if not messagebox.askyesno('Overlapping captions','Some captions appear together. Check their positions in the movie preview. Save anyway?',parent=w):return
        commit(draft,index[0]);w.destroy()
    for label,fn in [('Generate',generate),('Import SRT',load),('Export SRT',export)]:
        button(actions,label,fn).pack(side='left')
    row=ttk.Frame(left);row.pack(pady=6)
    for label,fn in [('Add caption',add),('Remove',remove),('Preview',preview)]:
        button(row,label,fn).pack(side='left')
    button(left,'Edit word starts',timing).pack()
    button(left,'Apply this style to all captions',style).pack()
    ttk.Label(left,textvariable=note,wraplength=355).pack(pady=8)
    bottom=ttk.Frame(w,padding=6);bottom.grid(row=1,columnspan=2,sticky='ew')
    def help_(*_):messagebox.showinfo('Captions',help_text,parent=w)
    button(bottom,'Help (F1)',help_).pack(side='left')
    button(bottom,'Save captions',save).pack(side='right')
    def cancel():
        try:
            changed=not store() or draft!=[c for c in layers if c['kind']==KIND]
        except ValueError:changed=True
        if not (busy[0] or changed) or messagebox.askyesno('Discard captions?','Discard this draft? Any pending transcription result will also be discarded.',parent=w):w.destroy()
    w.protocol('WM_DELETE_WINDOW',cancel)
    button(bottom,'Cancel',cancel).pack(side='right')
    w.bind('<F1>',help_)
    show(index[0])
