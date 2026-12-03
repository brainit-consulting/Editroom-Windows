"""Exercise the shelf, timed band, project persistence and B-roll relinking."""
import json,os,tempfile,time
from pathlib import Path
from unittest.mock import patch
import editor as e
from narration_smoke import press,children

def exercise(root):
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args[1])
    def settle():
        for _ in range(16):
            root.update()
            time.sleep(.025)
        assert not errors,errors
    root.geometry('960x680')
    settle()
    shelf=root.shelf
    base=e.helpguide.MEDIA/'Morning.mp4'
    cut=e.helpguide.MEDIA/'Evening.mp4'
    shelf.collect([base,cut])
    shelf.insert([base],None)
    settle()
    shelf.tree.selection_set(str(shelf.visible.index(cut)))
    shelf.broll.invoke()
    settle()
    dialog=root.grab_current()
    entries=[b for b in children(dialog) if b.winfo_class()=='TEntry']
    for entry,value in zip(entries[2:],[1,.5,2,0,35,95,5,1]):
        entry.delete(0,'end')
        entry.insert(0,str(value))
    press(dialog,'Apply changes')
    press(dialog,'Done')
    settle()
    band=next(w for w in root.winfo_children() if isinstance(w,e.t.Canvas) and w.find_withtag('layer0'))
    def drag(start,end):
        for event,seconds in [('<Motion>',start),('<ButtonPress-1>',start),('<B1-Motion>',end),('<ButtonRelease-1>',end)]:
            band.event_generate(event,x=round(seconds*band.winfo_width()/4),y=16)
            root.update()
        settle()
    drag(1.5,2)
    drag(3.5,3)
    press(root,'Undo')
    press(root,'Redo')
    path=d/'cut.json'
    def save():
        with patch.object(e.fd,'asksaveasfilename',return_value=str(path)):press(root,'Save as')
        return json.loads(path.read_text())
    data=save()
    layer=data['layers'][0]
    assert data['format']==6 and abs(layer['at']-1.5)<.02 and abs(layer['duration']-1.5)<.02,layer
    layer['path']=str(d/'missing.mp4')
    broken=d/'moved.json'
    broken.write_text(json.dumps(data))
    with patch.object(e.fd,'askopenfilename',side_effect=[str(broken),str(cut)]):press(root,'Open project')
    settle()
    path=d/'repaired.json'
    repaired=save()['layers'][0]
    assert Path(repaired['path'])==cut and repaired['width']==35 and repaired['trim']==.5
    root.destroy()
    print('Library placement, settings, band move and trim, undo, redo, format 6 and relink passed')

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder,patch.dict(os.environ,EDITROOM_MEDIA_HOME=folder),patch.object(e.t.Tk,'mainloop',exercise):
        d=Path(folder)
        e.main(d/'Recovery')
