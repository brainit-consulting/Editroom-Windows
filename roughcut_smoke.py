"""Exercise real silence detection, review, consent, save and undo."""
from pathlib import Path
import tempfile,os,time,json,subprocess as sp
from unittest.mock import patch
import editor as e,roughcuts as c,agents_ui as agents
from narration_smoke import press,children

def exercise(root):
    root.update();errors=[]
    root.report_callback_exception=lambda *a:errors.append(a[1])
    root.shelf.insert([movie],None)
    press(root,'Rough cut…');w=root.grab_current()
    table=next(x for x in children(w) if x.winfo_class()=='Treeview')
    press(w,'Suggest')
    deadline=time.monotonic()+5
    while not table.get_children() and time.monotonic()<deadline:
        root.update();time.sleep(.03)
    assert len(table.get_children())==1,errors
    press(w,'Keep / skip');assert table.item('0','values')[0]=='Skip'
    press(w,'Keep / skip')
    with patch.object(e.fd,'asksaveasfilename',return_value=str(d/'draft.json')):press(w,'Save new project')
    assert len(json.loads((d/'draft.json').read_text()))==1
    press(root,'Rough cut…');w=root.grab_current()
    combo=next(x for x in children(w) if x.winfo_class()=='TCombobox')
    combo.set('Remove quiet pauses');press(w,'Suggest')
    table=next(x for x in children(w) if x.winfo_class()=='Treeview')
    deadline=time.monotonic()+10
    while not table.get_children() and time.monotonic()<deadline:
        root.update();time.sleep(.03)
    assert len(table.get_children())==2,errors
    with patch.object(e.mb,'askyesno',return_value=True):press(w,'Apply to timeline')
    assert root.shelf.box.size()==2,errors
    press(root,'Undo');assert root.shelf.box.size()==1
    assert not errors,errors
    root.destroy()

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);movie=d/'Recording.mp4'
    os.environ.update(EDITROOM_MEDIA_HOME=tmp,EDITROOM_BRIDGE_DIR=str(d/'bridge'))
    sp.check_call(['ffmpeg','-loglevel','error','-f','lavfi','-i','testsrc2=size=320x180:rate=25:duration=6',
        '-f','lavfi','-i',"sine=frequency=440:duration=6,volume=enable='between(t,2,4)':volume=0",str(movie)])
    (d/'markers.json').write_text('[1, 1.5, 5]')
    rows=[e.clip(str(movie))]
    assert len(c.suggest(rows,before=.4,after=.4))==2
    assert len(c.suggest(rows,mode='both'))==2
    items=c.suggest(rows,mode='sound')
    assert abs(items[0]['end']-2.15)<.05 and abs(items[1]['start']-3.85)<.05
    assert abs(sum(x['end']-x['start'] for x in c.suggest(rows,mode='sound',target=2))-2)<.001
    agent=agents.Agents.__new__(agents.Agents)
    agent.rows=rows;agent.voices=[];agent.layers=[];agent.root=None
    agent.cut_words={(str(movie),0,rows[0]['end']):[('private',1)]}
    params=dict(revision=agents.describe(rows)['revision'],clip=1,share=True)
    with patch.object(e.mb,'askyesno',return_value=False):assert 'error' in agent.handle('clip_transcript',params,time.time()+5)
    with patch.object(e.mb,'askyesno',return_value=True):assert agent.handle('clip_transcript',params,time.time()+5)['words']==[('private',1)]
    with patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showerror',side_effect=AssertionError):e.main(d/'Recovery')
    # Windows may keep the movie locked briefly while the last preview decoder exits.
    deadline=time.monotonic()+10
    while True:
        try:
            movie.unlink()
            break
        except PermissionError:
            if time.monotonic()>=deadline:raise
            time.sleep(.05)
    print('Highlight overlap, silence, limit, sharing consent, review, save, apply and Undo passed.')
