"""Exercise profile discovery, registered native drop callbacks and Tk pointer drags."""
import os,tempfile,shutil,threading
from pathlib import Path
from unittest.mock import patch
import editor as e
from media_shelf import detect

def exercise(root):
    root.geometry("1220x710+20+20")
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(a[1])
    root.update()
    s=root.shelf
    assert s.native
    s.show(True)
    assert s.base==folder and source in s.visible
    s.folder(str(folder))
    assert s.file.exists()
    s.show(False)
    zone=s.importer
    assert zone.winfo_ismapped() and zone.winfo_height()>=100
    def native(event,files):
        callback=root.tk.call('bind',str(zone),event).split()[0]
        return root.tk.call(callback,*(['copy']*7),files,*(['']*7),str(zone),0,0)
    w=s.tree
    files=root.tk.call('list',str(source),str(second))
    native('<<DropEnter>>',files)
    assert s.drag_over and any(zone.itemcget(i,'text')=='Release to import' for i in zone.find_all() if zone.type(i)=='text')
    native('<<DropLeave>>',files)
    assert not s.drag_over
    native('<<DropEnter>>',files);native('<<Drop>>',files)
    assert not s.drag_over
    with patch.object(e.fd,'askopenfilenames',return_value=()) as browse:
        zone.event_generate('<Button-1>');root.update()
        assert browse.called
        zone.focus_force();root.update();zone.event_generate('<Return>');root.update()
        assert browse.call_count==2
    root.update()
    assert s.paths==[source,second] and not s.box.size()
    for row,side in [(0,0),(1,1),(1,0.5)]:
        w.selection_set(str(row))
        root.update()
        y=w.bbox(str(row))[1]+12
        w.event_generate('<ButtonPress-1>',x=55,y=y,time=1000*(1+s.box.size()))
        x=s.line.winfo_rootx()-w.winfo_rootx()+int((s.line.winfo_width()-2)*side)+1
        y=s.line.winfo_rooty()-w.winfo_rooty()+30
        w.event_generate('<B1-Motion>',x=x,y=y)
        assert s.line.find_withtag('drop')
        w.event_generate('<ButtonRelease-1>',x=x,y=y)
        root.update()
    assert s.box.size()==3 and second.name in s.box.get(1)
    next(b for f in root.winfo_children() for b in f.winfo_children() if isinstance(b,e.t.Button) and b['text']=='Undo').invoke()
    assert s.box.size()==2
    s.manage()
    assert second.exists() and s.box.size()==2
    assert not errors,errors
    root.destroy()
    for worker in threading.enumerate():
        if worker.name.endswith(('(thumbnail)','(decode)')):worker.join(12)

def check():
    global folder,source,second
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        source=folder/'First shot.mp4'
        second=folder/'Second shot.mp4'
        shutil.copy(e.helpguide.MEDIA/'Evening.mp4',source)
        shutil.copy(e.helpguide.MEDIA/'Morning.mp4',second)
        obs=folder/'obs-studio'
        profile=obs/'basic/profiles/Test'
        profile.mkdir(parents=True)
        (obs/'user.ini').write_text('[Basic]\nProfileDir=Test')
        for mode,section,key in [('Advanced','AdvOut','RecFilePath'),('Simple','SimpleOutput','FilePath')]:
            (profile/'basic.ini').write_text(f'[Output]\nMode={mode}\n[{section}]\n{key}={folder}')
            assert detect(obs)==folder
        with patch.dict(os.environ,APPDATA=tmp,EDITROOM_MEDIA_HOME=tmp),patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showwarning',side_effect=AssertionError('Unexpected warning')),patch.object(e.mb,'showerror',side_effect=AssertionError('Unexpected error')):
            e.main(folder/'Recovery')
    print('Profile discovery, native callback, multi-file library, drag insertion, undo and source preservation passed')

if __name__=='__main__':check()
