"""Exercise the Looks window and decode actual exports."""
from title_smoke import e,patch,children,press,Image,BytesIO,Path,json,os,tempfile
import looks
from PIL import ImageChops,ImageStat

def exercise(root):
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(a[1])
    root.geometry('960x720');root.update()
    root.shelf.insert([e.helpguide.MEDIA/'Morning.mp4',e.helpguide.MEDIA/'Evening.mp4'],None)
    press(root,'Looks');w=root.grab_current()
    def widgets(kind):return [v for v in children(w) if v.winfo_class()==kind]
    preset=next(v for v in widgets('TCombobox') if 'Golden hour' in v['values'])
    preset.set('Golden hour');preset.event_generate('<<ComboboxSelected>>');root.update()
    canvas=widgets('Canvas')[0]
    assert canvas.find_all() and canvas.image.width()==512,errors
    if os.getenv('LOOK_CAPTURE'):
        from PIL import ImageGrab
        ImageGrab.grab(window=w.winfo_id()).save('guide/looks.png')
    path=e.WORKSPACE/'preset.json'
    with patch.object(e.fd,'asksaveasfilename',return_value=str(path)):press(w,'Save preset')
    assert json.loads(path.read_text())['settings']==looks.PRESETS['Golden hour']
    press(w,'Reset look')
    with patch.object(e.fd,'askopenfilename',return_value=str(path)):press(w,'Load preset')
    for ctl in widgets('TCheckbutton'):ctl.invoke()
    press(w,'Apply looks');press(root,'Undo');press(root,'Redo')
    path=e.WORKSPACE/'movie.json'
    with patch.object(e.fd,'asksaveasfilename',return_value=str(path)):press(root,'Save as')
    data=json.loads(path.read_text())
    assert data['format']==13 and all(c['look']==looks.PRESETS['Golden hour'] for c in data['clips'])
    with patch.object(e.mb,'askyesnocancel',return_value=False),patch.object(e.fd,'askopenfilename',return_value=str(path)):press(root,'Open project')
    press(root,'Looks');w=root.grab_current()
    assert any(v.get()=='Golden hour' for v in widgets('TCombobox')) and not errors,errors
    press(w,'Cancel');root.destroy()

def render(d):
    src=d/'test.png'
    im=Image.new('RGB',(640,360),(140,150,155))
    im.paste((230,40,24),(160,80,320,260));im.save(src)
    frames={}
    for name,settings in dict(looks.PRESETS,grain={'grain':85},square={'aspect':'1:1'}).items():
        out=d/(name+'.mp4')
        e.render([dict(e.clip(str(src)),end=.6,look=settings)],str(out),'640:360')
        def frame(t):
            return Image.open(BytesIO(e.run(['ffmpeg','-v','error','-ss',str(t),'-i',str(out),'-frames:v','1','-f','image2pipe','-c:v','png','pipe:1']))).convert('RGB')
        frames[name]=a=frame(.04)
        if name in ('Handheld','grain'):assert ImageChops.difference(a,frame(.36)).getbbox(),name
    assert max(frames['Wide cinema'].getpixel((320,10)))<8
    assert max(frames['square'].getpixel((10,180)))<8
    assert max(frames['square'].getpixel((320,10)))>90
    p=frames['Film noir'].getpixel((220,120));assert max(p)-min(p)<6
    assert frames['Golden hour'].getpixel((350,180))[0]>frames['Cool night'].getpixel((350,180))[0]
    assert ImageStat.Stat(frames['grain'].crop((400,100,500,200))).stddev[0]>2
    b=e.tracks.make(str(e.helpguide.MEDIA/'Morning.mp4'),'B-roll',0,duration=1,width=55,border='On',look=dict(looks.PRESETS['Action'],grain=24))
    e.render([dict(e.clip(str(src)),end=1)],str(d/'combined.mp4'),'640:360',layers=[b,e.captions.make(0,1,'Caption')])
    for bad in ({'temperature':101},{'shake':True},{'aspect':'junk'},{'filter':'movie'}):
        try:looks.validate(bad)
        except ValueError:continue
        raise AssertionError(bad)

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=e.WORKSPACE) as tmp:
        e.WORKSPACE=Path(tmp);os.environ['EDITROOM_MEDIA_HOME']=tmp
        with patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showerror',side_effect=AssertionError):
            e.main(e.WORKSPACE/'Recovery')
        render(e.WORKSPACE)
    print('Looks UI, preset exchange, persistence, decoded effects and layered rendering passed')
