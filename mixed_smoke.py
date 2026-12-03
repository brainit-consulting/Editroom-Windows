import editor as e,tracks,updates,tempfile,json,math,array,time,os
from pathlib import Path
from unittest.mock import patch

def check():
    releases=[dict(tag_name='v'+v,prerelease=pre,draft=draft) for v,pre,draft in [('0.5.1',False,False),('0.10.0',True,False),('1.0.0',False,True)]]
    assert updates.newest(releases,'0.5.0',True)['tag_name']=='v0.10.0'
    assert updates.newest(releases,'0.5.0',False)['tag_name']=='v0.5.1'
    assert updates.newest(releases,'0.10.0',True) is None
    with tempfile.TemporaryDirectory(dir=e.WORKSPACE) as d:
        d=Path(d).resolve()
        def ff(*args):return e.run(['ffmpeg','-v','error',*map(str,args)])
        photo=d/'photo.png';logo=d/'logo.png';song=d/'music.wav';voice=d/'voice.wav'
        ff('-f','lavfi','-i','testsrc2=s=320x180','-frames:v','1',photo)
        ff('-f','lavfi','-i','color=red@0.7:s=80x40,format=rgba','-frames:v','1',logo)
        ff('-f','lavfi','-i','sine=frequency=400:duration=7',song)
        ff('-f','lavfi','-i','anullsrc','-t','1',voice)
        still=e.clip(str(photo));assert still['end']==5
        still.update(end=3,motion='Zoom in',transition=dict(effect='fade',seconds=.4))
        video=e.clip(str(e.helpguide.MEDIA/'Morning.mp4'));video['end']=2
        rows=[still,video]
        layers=[tracks.make(logo,'Overlay',.5,duration=1,x=0,y=0,width=40),tracks.make(song,'Music',0,trim=1,duration=5,fade_in=.1,fade_out=.1),tracks.make(song,'Effects',4,duration=.4)]
        voices=[dict(path=str(voice),at=2,duration=1,gain=1,bed=.15)]
        out=d/'movie.mp4'
        e.render(rows,out,'320:180','30','Compact',voices,layers)
        assert abs(e.clip(str(out))['end']-5)<.04
        def pixels(path,t):return ff('-ss',t,'-i',path,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-')
        assert pixels(out,0)!=pixels(out,2)
        def level(t):
            raw=ff('-ss',t,'-i',out,'-t','0.2','-ac','1','-f','s16le','-')
            a=array.array('h',raw);return math.sqrt(sum(v*v for v in a)/len(a))
        assert level(.6)>4*level(2.4)>0 and level(3.6)>4*level(2.4)
        plain=d/'still.mp4'
        e.render([dict(still,motion='Still',transition=None)],plain,'320:180','30','Compact',(),layers[:1])
        assert abs(e.clip(str(plain))['end']-3)<.04
        def red(t):
            b=pixels(plain,t);return sum(b[j]-b[j+1] for j in range(0,300,3))
        assert red(1)>red(0)+5000 and abs(red(2)-red(0))<1500
        assert tracks.waveform(song,96,54).startswith(b'\x89PNG')
        print('Timed alpha overlay, photo motion, transition, music duck and recovery, duration and waveform passed',flush=True)
        def exercise(root):
            errors=[];root.report_callback_exception=lambda *a:errors.append(a[1])
            root.update()
            s=root.shelf
            s.collect([photo,song]);assert len(s.paths)==2
            s.insert([photo,song],None)
            buttons={b['text']:b for f in root.winfo_children() for b in f.winfo_children() if isinstance(b,e.t.Button)}
            s.tree.selection_set('0');s.overlay.invoke();root.update()
            w=root.grab_current();assert w.title()=='Tracks and photos';w.destroy()
            project=d/'edit.json'
            with patch.object(e.fd,'asksaveasfilename',return_value=str(project)):buttons['Save as'].invoke()
            data=json.loads(project.read_text());assert data['format']==4 and len(data['layers'])==2
            with patch.object(e.fd,'askopenfilename',return_value=str(project)):buttons['Open project'].invoke()
            root.update()
            line=s.line
            x=line.winfo_width()-2
            line.event_generate('<Button-1>',x=x,y=20)
            line.event_generate('<ButtonRelease-1>',x=x//2,y=20)
            assert '2.5' in s.box.get(0)
            buttons['Undo'].invoke();assert '5.000' in s.box.get(0)
            for _ in range(40):root.update();time.sleep(.04)
            assert not errors,errors
            root.destroy()
        with patch.dict(os.environ,EDITROOM_MEDIA_HOME=str(d)),patch.object(e.t.Tk,'mainloop',exercise):
            e.main(d/'Recovery')
        print('Library import, overlay placement, save, reopen, photo resize and undo passed')
if __name__=='__main__':check()
