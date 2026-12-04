"""Check title authoring, persistence, retiming and rendered motion."""
import json, os, tempfile
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from io import BytesIO
import editor as e
import titles
from narration_smoke import children,press

def exercise(root):
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(a[1])
    root.geometry('960x720')
    root.update()
    root.shelf.insert([e.helpguide.MEDIA/'Morning.mp4'],None)
    press(root,'Titles')
    w=root.grab_current()
    def widget(kind):return next(v for v in children(w) if v.winfo_class()==kind)
    slider=widget('TScale')
    slider.set(45)
    slider.event_generate('<ButtonRelease-1>')
    root.update()
    assert widget('Listbox').size()==4
    widget('Text').delete('1.0','end')
    widget('Text').insert('1.0','A new day\nHarbour, 07:30')
    widget('TCombobox').set('Lower third')
    press(w,'Apply preset (replace keys)')
    root.update()
    assert widget('Canvas').image.width()==448
    widget('Canvas').event_generate('<Button-1>',x=90,y=180)
    press(w,'Store key')
    if os.environ.get('TITLE_CAPTURE'):
        from PIL import ImageGrab
        root.update()
        ImageGrab.grab(window=w.winfo_id()).save(os.environ['TITLE_CAPTURE'])
    press(w,'Save title')
    path=e.WORKSPACE/'titles.json'
    with patch.object(e.fd,'asksaveasfilename',return_value=str(path)):press(root,'Save as')
    data=json.loads(path.read_text())
    c=data['layers'][0]
    assert data['format']==10 and c['panel'] and c['keys'][1][1]==20.09,c
    root.update()
    for control in children(root):
        if control.winfo_class()=='Button' and control['text'] in ('Titles','Tracks','Transitions'):
            assert control.winfo_ismapped()
            assert control.winfo_rooty()+control.winfo_height()<=control.master.winfo_rooty()+control.master.winfo_height()
    press(root,'Undo');press(root,'Redo')
    with patch.object(e.mb,'askyesnocancel',return_value=False),patch.object(e.fd,'askopenfilename',return_value=str(path)):
        press(root,'Open project')
    press(root,'Tracks');press(root.grab_current(),'Edit title')
    w=root.grab_current()
    assert widget('Text').get('1.0','end-1c')==c['text']
    assert not errors,errors
    root.destroy()

def render(d):
    src=d/'black.mp4'
    e.run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=640x360:d=3',str(src)])
    c=titles.make(.25,2,'Motion',[[0,20,50,80,100],[50,50,50,120,100],[100,80,50,120,0]])
    parts=e.tracks.divide(c,1.05)
    assert parts[0]['keys'][-1][1:]==parts[1]['keys'][0][1:]
    out=d/'movie.mp4'
    e.render([e.clip(str(src))],str(out),'640:360',layers=parts)
    def pixels(t):
        data=e.run(['ffmpeg','-v','error','-ss',str(t),'-i',str(out),'-frames:v','1','-f','image2pipe','-c:v','png','pipe:1'])
        return Image.open(BytesIO(data)).convert('L')
    a,b,z=map(pixels,(.35,1.25,2.05))
    def bounds(im):return im.point(lambda p:255 if p>12 else 0).getbbox()
    assert bounds(a)[0]<bounds(b)[0]<bounds(z)[0]
    assert bounds(a)[2]-bounds(a)[0]<bounds(b)[2]-bounds(b)[0]
    assert z.getextrema()[1]<100 and b.getextrema()[1]>220
    assert not bounds(pixels(2.6))
    styles=[]
    for i,(anchor,size,panel,keys) in enumerate(titles.PRESETS.values()):
        styles.append(titles.make(.7*i,.7,'Line one\nLine two',keys,anchor=anchor,size=size,panel=panel))
    out=d/'presets.mp4'
    e.render([e.clip(str(src))],str(out),'640:360',layers=styles)
    assert all(bounds(pixels(.35+.7*i)) for i in range(len(styles)))
    for invalid in ('','{override}',chr(92)+'N'):
        try:titles.make(**dict(c,text=invalid))
        except ValueError:continue
        raise AssertionError(invalid)

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=e.WORKSPACE) as tmp:
        e.WORKSPACE=Path(tmp)
        os.environ['EDITROOM_MEDIA_HOME']=tmp
        render(e.WORKSPACE)
        with patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showerror',side_effect=AssertionError):
            e.main(e.WORKSPACE/'Recovery')
    print('Title motion, scale, opacity, split, placement, undo and reopen passed')
