"""Exercise the real editor geometry, keyboard hints and compact buttons."""
from pathlib import Path
from unittest.mock import patch
import tempfile
import editor as e

def exercise(root):
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    root.update()
    buttons={b['text']:b for f in root.winfo_children() for b in f.winfo_children() if isinstance(b,e.t.Button)}
    bar,status=root.hint_bar
    with patch.object(e.fd,'askopenfilenames',return_value=[str(e.helpguide.MEDIA/'Morning.mp4')]):
        buttons['Import video'].invoke()
    for size in ('960x680','1120x710','1366x768','1600x900','960x680'):
        root.geometry(size+'+0+0')
        root.update()
        print(size,root.winfo_geometry())
        for parent in [root,*root.winfo_children()]:
            rects=[]
            for w in [*parent.pack_slaves(),*parent.place_slaves()]:
                if not w.winfo_ismapped():continue
                x,y=w.winfo_rootx()-parent.winfo_rootx(),w.winfo_rooty()-parent.winfo_rooty()
                right,bottom=x+w.winfo_width(),y+w.winfo_height()
                assert 0<=x<right<=parent.winfo_width() and 0<=y<bottom<=parent.winfo_height(),(w,x,y,right,bottom,parent.winfo_geometry())
                for other,l,t,r,b in rects:
                    assert right<=l or x>=r or bottom<=t or y>=b,(w,other)
                rects.append((w,x,y,right,bottom))
        for name in e.action_icons.paths:
            w=buttons[name]
            assert w.winfo_ismapped() and w['compound']=='none'
            for start,end in [('<Enter>','<Leave>'),('<FocusIn>','<FocusOut>')]:
                w.event_generate(start)
                assert bar['text'].startswith(name+'   '),name
                w.event_generate(end)
                assert str(bar['textvariable'])==str(status)
    buttons['Duplicate'].invoke()
    assert root.shelf.box.size()==2
    buttons['Undo'].invoke()
    assert root.shelf.box.size()==1
    assert not errors,errors
    root.destroy()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d,patch.object(e.t.Tk,'mainloop',exercise):
        e.main(Path(d))
