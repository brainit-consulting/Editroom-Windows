from title_smoke import e,patch,children,press,Image,BytesIO,Path,json,os,tempfile
import captions as c

def exercise(root):
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(a[1])
    root.geometry('960x720');root.update()
    root.shelf.insert([e.helpguide.MEDIA/'Morning.mp4'],None)
    press(root,'Captions')
    w=root.grab_current()
    def widget(kind):return next(v for v in children(w) if v.winfo_class()==kind)
    path=e.WORKSPACE/'practice.srt'
    path.write_text(c.srt([c.make(.1,2,'A new day begins'),c.make(2.1,1,'Watch the light')]))
    with patch.object(e.fd,'askopenfilename',return_value=str(path)):press(w,'Import SRT')
    widget('Text').insert('end','.')
    next(v for v in children(w) if v.winfo_class()=='TCheckbutton' and 'Highlight' in v['text']).invoke()
    with patch.object(c.simpledialog,'askstring',return_value='0 .3 .8 1.4'):press(w,'Edit word starts')
    press(w,'Preview');root.update()
    with patch.object(e.fd,'asksaveasfilename',return_value=str(path)):press(w,'Export SRT')
    assert c.parse(path.read_text())[0]['text']=='A new day begins.'
    assert widget('Canvas').image.width()==384
    if os.getenv('CAPTURE_CAPTIONS'):
        from PIL import ImageGrab
        ImageGrab.grab(window=w.winfo_id()).save('guide/captions.png')
    press(w,'Save captions')
    press(root,'Undo');press(root,'Redo')
    path=e.WORKSPACE/'project.json'
    with patch.object(e.fd,'asksaveasfilename',return_value=str(path)):press(root,'Save as')
    data=json.loads(path.read_text())
    assert data['format']==11 and data['layers'][0]['highlight'] and len(data['layers'][0]['marks'])==4
    with patch.object(e.mb,'askyesnocancel',return_value=False),patch.object(e.fd,'askopenfilename',return_value=str(path)):press(root,'Open project')
    press(root,'Captions');w=root.grab_current()
    assert widget('Text').get('1.0','end-1c')=='A new day begins.'
    assert not errors,errors
    root.destroy()

def render(d):
    cue=c.group([('Blue',0),('moon',.45)],.25,2)[0]
    assert c.parse(c.srt([cue]))[0]['text']=='Blue moon'
    assert c.revise(cue,text='New moon')['marks']==cue['marks']
    assert c.revise(cue,text='Moon')['marks'] is None
    try:c.parse('bad')
    except ValueError:pass
    else:raise AssertionError
    src=d/'black.mp4';out=d/'movie.mp4'
    e.run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=640x360:d=2',str(src)])
    e.render([e.clip(str(src))],str(out),'640:360',layers=[c.revise(cue,highlight=True,accent='#FF0000',size=100)])
    def red(t):
        frame=Image.open(BytesIO(e.run(['ffmpeg','-v','error','-ss',str(t),'-i',str(out),'-frames:v','1','-f','image2pipe','-c:v','png','pipe:1']))).convert('RGB')
        return [i%640 for i,(r,g,b) in enumerate(frame.getdata()) if r>155 and g<90 and b<90]
    assert min(red(.9))>max(red(.4)) and not red(1.7)

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=e.WORKSPACE) as tmp:
        e.WORKSPACE=Path(tmp);os.environ['EDITROOM_MEDIA_HOME']=tmp
        render(e.WORKSPACE)
        with patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showerror',side_effect=AssertionError):
            e.main(e.WORKSPACE/'Recovery')
    print('Caption render, timing, SRT, editing and persistence passed')
