"""Exercise motion authoring and decoded exports."""
from title_smoke import e,patch,children,press,Image,BytesIO,Path,json,os,tempfile
import motion_keys as m

def exercise(root):
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(a[1])
    root.geometry('960x720');root.update()
    root.shelf.insert([e.helpguide.MEDIA/'Morning.mp4',e.helpguide.MEDIA/'Evening.mp4'],None)
    press(root,'Motion');w=root.grab_current()
    def widget(kind):return next(v for v in children(w) if v.winfo_class()==kind)
    press(w,'Apply preset (replace keys)')
    slider=widget('TScale');slider.set(50);slider.event_generate('<ButtonRelease-1>');root.update()
    canvas=widget('Canvas')
    assert canvas.image.width()==512
    canvas.event_generate('<Button-1>',x=256,y=144)
    canvas.event_generate('<B1-Motion>',x=270,y=144)
    canvas.event_generate('<ButtonRelease-1>',x=270,y=144);root.update()
    assert widget('Listbox').size()==3,errors
    if os.getenv('MOTION_CAPTURE'):
        from PIL import ImageGrab
        ImageGrab.grab(window=w.winfo_id()).save('guide/motion.png')
    press(w,'Copy motion')
    target=widget('TCombobox');target.current(1);target.event_generate('<<ComboboxSelected>>');root.update()
    press(w,'Paste motion');press(w,'Save motion')
    press(root,'Undo');press(root,'Redo')
    path=e.WORKSPACE/'motion.json'
    with patch.object(e.fd,'asksaveasfilename',return_value=str(path)):press(root,'Save as')
    data=json.loads(path.read_text())
    assert data['format']==12 and data['clips'][0]['transforms']==data['clips'][1]['transforms']
    with patch.object(e.mb,'askyesnocancel',return_value=False),patch.object(e.fd,'askopenfilename',return_value=str(path)):press(root,'Open project')
    press(root,'Motion');w=root.grab_current()
    assert widget('Listbox').size()==3 and not errors,errors
    press(w,'Cancel')
    data['layers']=[e.tracks.make(str(e.helpguide.MEDIA/'Evening.mp4'),'B-roll',0,width=32,duration=2,border='On')]
    path.write_text(json.dumps(data))
    with patch.object(e.mb,'askyesnocancel',return_value=False),patch.object(e.fd,'askopenfilename',return_value=str(path)):press(root,'Open project')
    press(root,'Motion');w=root.grab_current()
    target=widget('TCombobox');target.current(2);target.event_generate('<<ComboboxSelected>>');root.update()
    preset=next(v for v in children(w) if v.winfo_class()=='TCombobox' and 'Slide in' in v['values'])
    preset.set('Inset to full frame');press(w,'Apply preset (replace keys)')
    canvas=widget('Canvas')
    assert canvas.find_all() and canvas.type(canvas.find_all()[0])=='image',errors
    for x,y,u,v in [(492,268,470,250),(410,156,430,156)]:
        canvas.event_generate('<Button-1>',x=x,y=y)
        canvas.event_generate('<ButtonRelease-1>',x=u,y=v);root.update()
    press(w,'Save motion')
    with patch.object(e.fd,'asksaveasfilename',return_value=str(path)):press(root,'Save as')
    keys=json.loads(path.read_text())['layers'][0]['transforms']
    assert keys[-1][3]==312.5 and keys[0][3]<100 and keys[0][4]!=0,(keys,errors)
    assert not errors,errors
    root.destroy()

def render(d):
    src=d/'black.mp4';red=d/'red.mp4';pic=d/'red.png'
    Image.new('RGB',(320,180),'red').save(pic)
    for name,color in [(src,'black'),(red,'red')]:
        e.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color={color}:s=640x360:d=3',str(name)])
    keys=[[0,20,50,25,0,100],[50,50,50,45,90,100],[100,80,50,25,180,0]]
    for kind in ('Picture','Photo','Overlay','B-roll'):
        rows=[e.clip(str(src))];layers=[]
        opts=m.validate(keys,'Smooth')
        if kind in ('Picture','Photo'):rows=[dict(e.clip(str(pic if kind=='Photo' else red)),end=2,**opts)]
        else:layers=[e.tracks.make(str(pic if kind=='Overlay' else red),kind,.5,width=100,duration=2,**opts)]
        out=d/(kind+'.mp4')
        e.render(rows,str(out),'640:360','25',layers=layers)
        def sample(t):
            frame=Image.open(BytesIO(e.run(['ffmpeg','-v','error','-ss',str(t),'-i',str(out),'-frames:v','1','-f','image2pipe','-c:v','png','pipe:1']))).convert('RGB')
            channel=frame.getchannel('R')
            return channel.point(lambda p:255 if p>12 else 0).getbbox(),channel.getextrema()[1]
        if layers:assert not sample(.2)[0] and not sample(2.7)[0]
        (a,_),(b,_),(z,alpha)=[sample(t+(.5 if layers else 0)) for t in (.08,1,1.64)]
        print(kind,a,b,z,alpha,flush=True)
        assert a[0]<b[0]<z[0] and b[3]-b[1]>b[2]-b[0] and 20<alpha<140
    assert m.sample(keys,25,'Ease in')[1]<m.sample(keys,25,'Ease out')[1]
    a,b=e.tracks.divide(layers[0],1.5)
    assert a['transforms'][-1][1:]==b['transforms'][0][1:]
    try:m.validate([[0,0,0,1,0,0]])
    except ValueError:pass
    else:raise AssertionError

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=e.WORKSPACE) as tmp:
        e.WORKSPACE=Path(tmp);os.environ['EDITROOM_MEDIA_HOME']=tmp
        with patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showerror',side_effect=AssertionError):
            e.main(e.WORKSPACE/'Recovery')
        render(e.WORKSPACE)
    print('Visual motion passed')
