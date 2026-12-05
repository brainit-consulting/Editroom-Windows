"""Optional end-to-end check with a short English speech WAV and cached small.en."""
import time,sys
from caption_smoke import e,patch,children,press,Path,json,os,tempfile

def exercise(root):
    root.update()
    root.shelf.insert([src],None)
    press(root,'Captions')
    w=root.grab_current()
    box=next(v for v in children(w) if v.winfo_class()=='Listbox')
    press(w,'Generate')
    deadline=time.monotonic()+120
    while not box.size() and time.monotonic()<deadline:
        root.update()
        time.sleep(.05)
    assert box.size(),[v['text'] for v in children(w) if v.winfo_class()=='TLabel']
    next(v for v in children(w) if v.winfo_class()=='TCheckbutton' and 'Highlight' in v['text']).invoke()
    press(w,'Apply this style to all captions')
    press(w,'Save captions')
    with patch.object(e.fd,'asksaveasfilename',return_value=str(project)):press(root,'Save as')
    data=json.loads(project.read_text())
    assert all(c['marks'] and c['highlight'] for c in data['layers'])
    print([c['text'] for c in data['layers']])
    root.destroy()
    e.render(data['clips'],str(folder/'review.mp4'),'1280:720',layers=data['layers'])

if __name__=='__main__':
    folder=Path(sys.argv[2]).resolve()
    folder.mkdir(parents=True,exist_ok=False)
    e.WORKSPACE=folder
    os.environ['EDITROOM_MEDIA_HOME']=str(folder)
    src=folder/'speech.mp4'
    project=folder/'review.json'
    e.run(['ffmpeg','-v','error','-stream_loop','-1','-i',str(e.helpguide.MEDIA/'Morning.mp4'),'-i',sys.argv[1],'-map','0:v','-map','1:a','-shortest',str(src)])
    with patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showerror',side_effect=AssertionError):
        e.main(folder/'Recovery')
