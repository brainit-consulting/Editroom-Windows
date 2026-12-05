"""Upgrade a format-12 project via the UI and decode a mixed 1080p export."""
from title_smoke import e,patch,children,press,Path,json,os,tempfile

def exercise(root):
    errors=[]
    root.report_callback_exception=lambda *a:errors.append(a[1])
    root.update()
    old=e.WORKSPACE/'before.json';new=e.WORKSPACE/'after.json'
    media=e.helpguide.MEDIA
    rows=[e.clip(str(media/f)) for f in ('Morning.mp4','Evening.mp4')]
    rows[0].update(transition=dict(effect='fade',seconds=.6),**e.mk.validate(e.mk.presets(50,50)['Cinematic push-in'],'Smooth'))
    layers=[e.tracks.make(rows[1]['path'],'B-roll',.5,width=100,duration=2,border='On',**e.mk.validate(e.mk.presets(50,50)['Inset to full frame'],'Smooth')),
            e.captions.make(.1,3,'Morning into evening',highlight=True,marks=[0,.3,.65])]
    original=json.dumps(dict(format=12,clips=rows,layers=layers,narration=[]))
    old.write_text(original)
    with patch.object(e.fd,'askopenfilename',return_value=str(old)):press(root,'Open project')
    press(root,'Looks');w=root.grab_current()
    target,preset,aspect=[v for v in children(w) if v.winfo_class()=='TCombobox']
    def choose(v,i):
        v.current(i);v.event_generate('<<ComboboxSelected>>');root.update()
        assert next(c for c in children(w) if c.winfo_class()=='Canvas').find_all(),errors
    choose(preset,1);choose(target,2);choose(preset,4)
    press(w,'Apply looks')
    with patch.object(e.fd,'asksaveasfilename',return_value=str(new)):press(root,'Save as')
    assert old.read_text()==original and not errors,errors
    data=json.loads(new.read_text())
    assert data['format']==13 and data['layers'][0]['look']==e.looks.PRESETS['Film noir']
    assert data['clips'][0]['transforms']==rows[0]['transforms']
    with patch.object(e.fd,'askopenfilename',return_value=str(new)):press(root,'Open project')
    assert not errors,errors
    root.destroy()
    out=str(e.WORKSPACE/'movie.mp4')
    e.render(data['clips'],out,'1920:1080','30000/1001',layers=data['layers'])
    e.run(['ffmpeg','-v','error','-xerror','-i',out,'-f','null','-'])
    streams=json.loads(e.run(['ffprobe','-v','error','-show_streams','-of','json',out]))['streams']
    video,audio=streams
    assert video['width']==1920 and video['height']==1080
    assert abs(float(video['duration'])-float(audio['duration']))<.05
    assert abs(float(video['duration'])-e.tracks.length(rows))<.05
    print('Upgrade, original preservation and full 1080p decode passed',video['duration'],audio['duration'])

if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=e.WORKSPACE) as tmp:
        e.WORKSPACE=Path(tmp);os.environ['EDITROOM_MEDIA_HOME']=tmp
        with patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showerror',side_effect=AssertionError):
            e.main(e.WORKSPACE/'Recovery')
