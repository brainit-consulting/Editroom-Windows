"""Place a pointer, verify preview, undo, reopen and edit the saved cue."""
import json, os, tempfile, time
from pathlib import Path
from unittest.mock import patch
import editor as e
from narration_smoke import children, press

def exercise(root):
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args[1])
    root.update()
    src=e.helpguide.MEDIA/'Morning.mp4'
    root.shelf.insert([src],None)
    press(root,'Tutorial')
    w=root.grab_current()
    canvas=next(b for b in children(w) if b.winfo_class()=='Canvas')
    canvas.event_generate('<Button-1>',x=432,y=162)
    canvas.event_generate('<Shift-Button-1>',x=144,y=81)
    press(w,'Preview target')
    assert canvas.photo.width()==576
    press(w,'Save cue')
    path=e.WORKSPACE/'cue.json'
    with patch.object(e.fd,'asksaveasfilename',return_value=str(path)):press(root,'Save as')
    data=json.loads(path.read_text())
    c=data['layers'][0]
    assert data['format']==7 and (c['x'],c['y'],c['start_x'],c['start_y'])==(75,50,25,25)
    press(root,'Undo')
    press(root,'Redo')
    with patch.object(e.mb,'askyesnocancel',return_value=False),patch.object(e.fd,'askopenfilename',return_value=str(path)):
        press(root,'Open project')
    press(root,'Tracks')
    press(root.grab_current(),'Edit pointer')
    assert root.grab_current().title()=='Tutorial pointer'
    assert not errors,errors
    root.destroy()

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        e.WORKSPACE=Path(tmp)
        os.environ['EDITROOM_MEDIA_HOME']=tmp
        with patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showerror',side_effect=AssertionError):
            e.main(e.WORKSPACE/'Recovery')
    print('Tutorial placement and reopen passed')
