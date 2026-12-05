"""Exercise the interactive recorder against an animated, local test window."""
import os,tempfile,time,json,sys
from pathlib import Path
from unittest.mock import patch
import editor as e
from narration_smoke import children,press

def exercise(r):
    errors=[]
    r.report_callback_exception=lambda *a:errors.append(a[1])
    source=e.t.Toplevel(r);source.title('ReelChisel motion fixture')
    label=e.t.Label(source,width=48,height=12);label.pack()
    def animate():
        label.configure(text=str(time.monotonic()),bg=['cyan','orange'][int(time.monotonic()*4)%2])
        source.after(40,animate)
    animate();r.update()
    press(r,'Record…');w=r.recorder
    combo=next(x for x in children(w) if x.winfo_class()=='TCombobox')
    combo.set(next(v for v in combo['values'] if 'ReelChisel motion fixture' in v))
    def wait(test,seconds=18):
        deadline=time.monotonic()+seconds
        while not test():
            r.update();time.sleep(.02)
            if errors:raise errors[0]
            if time.monotonic()>deadline:raise AssertionError([x.cget('text') for x in children(w) if x.winfo_class() in ('Label','TLabel')])
    def ready(name):
        return any(x.winfo_class()=='TButton' and x['text']==name and x.instate(['!disabled']) for x in children(w))
    def delay(n):
        end=time.monotonic()+n;wait(lambda:time.monotonic()>end)
    next(x for x in children(w) if x.winfo_class()=='TCheckbutton' and 'Editable.json' in str(x['text'])).invoke()
    press(w,'Preview');wait(lambda:ready('Record  F9'))
    press(w,'Record  F9');press(w,'Cancel  F10');assert not list(d.glob('Take-*'))
    press(w,'Record  F9');wait(lambda:ready('Pause  F9'));delay(2)
    wait(lambda:any(getattr(x,'last',None) for x in children(w)))
    press(w,'Highlight  F8');press(w,'Pause  F9');wait(lambda:ready('Resume  F9'))
    canvas=next(x for x in children(w) if getattr(x,'last',None))
    previous=canvas.last
    press(w,'Resume  F9');wait(lambda:ready('Pause  F9'))
    wait(lambda:canvas.last is not previous)
    delay(1)
    press(w,'Stop  F10');wait(lambda:bool(r.shelf.paths))
    path=r.shelf.paths[0];info=e.clip(str(path))
    assert 2<info['end']<8 and not info['audio'],info
    assert len(info['highlights'])==1
    assert len(json.loads((path.parent/'markers.json').read_text()))==1
    import recording
    project=path.parent/'Editable.json'
    data=json.loads(project.read_text())
    assert len(data['clips'])==2 and not data['layers']
    assert len(data['clips'][0]['highlights'])==1
    assert all((path.parent/c['path']).is_file() for c in data['clips'])
    with patch.object(e.fd,'askopenfilename',return_value=str(project)):
        press(r,'Open project')
    assert r.shelf.box.size()==2,errors
    original=path.read_bytes()
    (path.parent/'parts.txt').write_text('invalid manifest')
    recovered=recording.recover(path.parent)
    restored=e.clip(str(recovered))
    assert restored['highlights']==info['highlights'] and abs(restored['end']-info['end'])<.1
    assert path.read_bytes()==original and recovered!=path
    press(w,'Close');r.destroy();print('Preview, cancel, capture, mark, pause, resume, stop and import passed')

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    os.environ.update(EDITROOM_MEDIA_HOME=tmp,EDITROOM_BRIDGE_DIR=str(d/'bridge'))
    (d/'recording.json').write_text(json.dumps(dict(folder=tmp)))
    with patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showerror',side_effect=AssertionError):e.main(d/'Recovery')
    # The editor starts asynchronous preview decoders. Wait for Windows to release
    # this test's temporary source files before TemporaryDirectory removes the tree.
    deadline=time.monotonic()+10
    for source in d.rglob('video.mkv'):
        while True:
            try:
                source.unlink()
                break
            except PermissionError:
                if time.monotonic()>=deadline:raise
                time.sleep(.05)
