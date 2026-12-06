"""Exercise the real Studio controls, persistence and decoded audio timing."""
import json,math,os,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
import editor as e
import narration as n

def children(w):
    for child in w.winfo_children():
        yield child
        yield from children(child)

def press(w,label):
    next(x for x in children(w) if x.winfo_class() in ('Button','TButton') and x['text']==label).invoke()
    w.update()

def check(kokoro=False):
    with patch.object(n,'config',return_value={'python':''}),patch.object(n,'execute',return_value='Example'):
        assert n.choices()[0].startswith('Kokoro / ') and 'Windows / Example' in n.choices()
    errors=[]
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder)
        settings=dict(n.config(),folder=str(d))
        cfg=d/'speech.json'
        cfg.write_text(json.dumps(settings))
        def exercise(root):
            root.report_callback_exception=lambda *args:errors.append(args[1])
            root.update()
            with patch.object(e.fd,'askopenfilenames',return_value=[str(e.helpguide.MEDIA/'Morning.mp4')]):
                press(root,'Import video')
            press(root,'Narration')
            w=root.grab_current()
            combo=next(x for x in children(w) if x.winfo_class()=='TCombobox')
            combo.set(next(v for v in combo['values'] if v.startswith('Kokoro' if kokoro else 'Windows')))
            script=next(x for x in children(w) if isinstance(x,e.t.Text))
            script.insert('1.0','Welcome aboard.')
            start=next(x for x in children(w) if x.winfo_class()=='TEntry' and x.get()=='2.000')
            start.delete(0,'end')
            start.insert(0,'0.6')
            listing=next(x for x in children(w) if isinstance(x,e.t.Listbox))
            press(w,'Generate and add')
            deadline=time.time()+480
            while not listing.size() and not errors and time.time()<deadline:
                root.update()
                time.sleep(.05)
                if any('failed' in str(x.cget('text')).lower() for x in children(w) if isinstance(x,e.t.Label)):
                    raise AssertionError([x.cget('text') for x in children(w) if isinstance(x,e.t.Label)])
            if errors:raise errors[0]
            assert listing.size()==1
            press(w,'Done')
            project=d/'project.json'
            def save():
                with patch.object(e.fd,'asksaveasfilename',return_value=str(project)):press(root,'Save as')
                return json.loads(project.read_text())
            press(root,'Undo')
            assert isinstance(save(),list)
            press(root,'Redo')
            data=save()
            take=data['narration'][0]
            if kokoro:assert any(text.lower()=='welcome' for text,t in take['words'])
            assert take['text']=='Welcome aboard.' and take['at']==.6
            moved=d/'moved.wav'
            Path(take['path']).rename(moved)
            with patch.object(e.fd,'askopenfilename',side_effect=[str(project),str(moved)]):
                press(root,'Open project')
            assert Path(save()['narration'][0]['path'])==moved
            output=d/'out.mp4'
            with patch.object(e.fd,'asksaveasfilename',return_value=str(output)):press(root,'Export MP4')
            deadline=time.time()+50
            while not output.exists() and time.time()<deadline:
                root.update()
                time.sleep(.05)
            assert abs(e.clip(str(output))['end']-4)<.03
            def peak(start,length):
                raw=e.run(['ffmpeg','-v','error','-ss',str(start),'-i',str(output),'-t',str(length),'-f','u8','-'])
                return max(abs(v-128) for v in raw)
            assert peak(0,.45)<2 and peak(.6,2)>3
            press(root,'Narration')
            w=root.grab_current()
            with patch.object(n.fd,'askopenfilename',return_value=str(moved)):
                press(w,'Import audio')
            press(w,'Add to track')
            listing=next(x for x in children(w) if isinstance(x,e.t.Listbox))
            assert listing.size()==2
            listing.selection_set(1)
            listing.event_generate('<<ListboxSelect>>')
            root.update()
            press(w,'Update selected')
            listing.selection_set(1)
            press(w,'Remove selected')
            assert listing.size()==1 and moved.exists()
            press(w,'Done')
            assert not errors,errors
            root.destroy()
        with patch.object(n,'CONFIG',cfg),patch.object(e.t.Tk,'mainloop',exercise),patch.object(e,'WORKSPACE',d):
            e.main(d/'recovery')
        print('Studio generation, placement, undo, redo, save, relink and timed speech export passed')

def mix_check():
    import array
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder)
        src=str(d/'video.mp4')
        wav=str(d/'voice.wav')
        out=str(d/'mixed.mp4')
        e.run(['ffmpeg','-v','error','-f','lavfi','-i','color=d=2','-f','lavfi','-i','sine=frequency=440:duration=2',src])
        e.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=880:duration=1',wav])
        voice=dict(path=wav,at=.5,duration=1,gain=1,bed=.2)
        e.render([dict(e.clip(src),end=1),dict(e.clip(src),start=1)],out,'1280:720',voices=[voice])
        raw=array.array('f',e.run(['ffmpeg','-v','error','-i',out,'-ac','1','-ar','8000','-f','f32le','-']))
        def power(at,hz):
            import cmath
            return abs(sum(x*cmath.exp(2j*math.pi*hz*i/8000) for i,x in enumerate(raw[int(at*8000):int(at*8000)+800])))
        before=power(.2,440)
        assert .12<power(.9,440)/before<.28 and power(1.7,440)>.8*before
        assert power(.9,880)>10 and power(1.2,880)>10 and power(.2,880)<1
        print('Decoded music drops under narration across a cut and returns afterward')

if __name__=='__main__':
    mix_check()
    check('--kokoro' in sys.argv)
