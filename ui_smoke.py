import editor as e
import tempfile
from pathlib import Path
from unittest.mock import patch
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
    src=str(Path(d)/'sample.mp4')
    e.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=d=2',src])
    def exercise(root):
        root.update()
        widgets=root.winfo_children()
        buttons={b['text']:b for f in widgets for b in f.winfo_children() if isinstance(b,e.t.Button)}
        box=next(w for w in widgets if isinstance(w,e.t.Listbox))
        canvas=next(w for w in widgets if isinstance(w,e.t.Canvas))
        buttons['Export settings'].invoke()
        settings=next(w for w in root.winfo_children() if isinstance(w,e.t.Toplevel))
        menus=[w for w in settings.winfo_children() if isinstance(w,e.t.OptionMenu)]
        assert len(menus)==3
        menus[1]['menu'].invoke(1)
        assert menus[1].getvar(menus[1].cget('textvariable'))=='25'
        settings.destroy()
        buttons['Import video'].invoke()
        canvas.event_generate('<Button-1>',x=canvas.winfo_width()//4,y=25)
        import time
        monitor=next(w for w in widgets if isinstance(w,e.t.Label))
        deadline=time.monotonic()+6
        while not monitor.cget('image') and time.monotonic()<deadline:
            root.update()
            time.sleep(.01)
        assert monitor.frame.width()*9==monitor.frame.height()*16 and monitor.frame.width()>=384
        canvas.event_generate('<B1-Motion>',x=canvas.winfo_width()//4,y=25)
        # A centered zoom changes pixel scale but keeps ruler and picture aligned.
        clock=next(w for w in widgets if any(x.winfo_class()=='TScrollbar' and str(x['orient'])=='horizontal' for x in w.winfo_children()) and any(x.winfo_class()=='Canvas' for x in w.winfo_children()))
        ruler=next(x for x in clock.winfo_children() if x.winfo_class()=='Canvas')
        zoom=next(x for x in clock.winfo_children() if x.winfo_class()=='TButton' and x['text']=='+')
        zoom.invoke()
        zoom.invoke()
        root.update()
        assert canvas.canvasx(0)>0 and abs(canvas.canvasx(0)-ruler.canvasx(0))<2
        ruler.event_generate('<Button-1>',x=ruler.winfo_width()//2,y=8)
        next(x for x in clock.winfo_children() if x.winfo_class()=='TButton' and 'Fit' in x['text']).invoke()
        root.update()
        assert canvas.canvasx(0)==0
        canvas.event_generate('<Button-1>',x=canvas.winfo_width()//4,y=25)
        buttons['Split'].invoke()
        assert box.size()==2 and '0.500' in box.get(0)
        buttons['Undo'].invoke()
        assert box.size()==1
        buttons['Redo'].invoke()
        assert box.size()==2
        width=canvas.winfo_width()
        canvas.event_generate('<Shift-Button-1>',x=width//10,y=25)
        canvas.event_generate('<B1-Motion>',x=width*3//4,y=25)
        canvas.event_generate('<ButtonRelease-1>',x=width*3//4,y=25)
        assert '2.000' in box.get(0) and box.curselection()==(1,)
        assert canvas.cget('cursor')=='hand2' and any(canvas.type(item)=='oval' for item in canvas.find_withtag('cursor'))
        buttons['Undo'].invoke()
        assert '0.500' in box.get(0)
        buttons['Fades'].invoke()
        dialog=next(w for w in root.winfo_children() if isinstance(w,e.t.Toplevel))
        entry=next(w for w in dialog.winfo_children() if isinstance(w,e.t.Entry))
        entry.insert('end','.2')
        next(w for w in dialog.winfo_children() if isinstance(w,e.t.Button) and w['text']=='Apply fades').invoke()
        buttons['Colour'].invoke()
        dialog=next(w for w in root.winfo_children() if isinstance(w,e.t.Toplevel))
        for w in dialog.winfo_children():
            if isinstance(w,e.t.Scale) and w.cget('label')=='Saturation':w.set(0)
        next(w for w in dialog.winfo_children() if isinstance(w,e.t.Button) and w['text']=='Apply colour').invoke()
        project=str(Path(d)/'test.json')
        with patch.object(e.fd,'asksaveasfilename',return_value=project):
            buttons['Save as'].invoke()
        assert e.json.loads(Path(project).read_text())[0]['fade_in']==.2
        assert e.json.loads(Path(project).read_text())[0]['grade']['Saturation']==0
        buttons['Remove'].invoke()
        with patch.object(e.fd,'askopenfilename',return_value=project),patch.object(e.mb,'askyesnocancel',side_effect=[None,False]):
            buttons['Open project'].invoke()
            assert box.size()==1
            buttons['Open project'].invoke()
            assert box.size()==2
        buttons['Undo'].invoke()
        assert box.size()==2
        backups=list((Path(d)/'recovery').glob('*.json'))
        assert len(backups)>=2
        current=next(p for p in backups if len(e.json.loads(p.read_text()))==2)
        with patch.object(e.fd,'askopenfilename',return_value=str(current)) as choose:
            buttons['Recover'].invoke()
            assert Path(choose.call_args.kwargs['initialdir'])==Path(d)/'recovery'
        assert box.size()==2 and current.exists()
        print('Recovery snapshot isolation and reopening passed')
        moved=Path(d)/'moved.json'
        moved.write_text(e.json.dumps([dict(c,path=str(Path(d)/'missing.mp4'),audio=True)
                                       for c in e.json.loads(Path(project).read_text())]))
        with patch.object(e.fd,'askopenfilename',side_effect=[str(moved),'']):
            buttons['Open project'].invoke()
            assert box.size()==2
        with patch.object(e.fd,'askopenfilename',side_effect=[str(moved),src]) as choose:
            buttons['Open project'].invoke()
            assert choose.call_count==2
        repaired=Path(d)/'repaired.json'
        with patch.object(e.fd,'asksaveasfilename',return_value=str(repaired)):
            buttons['Save as'].invoke()
        assert all(Path(c['path'])==Path(src).resolve() and not c['audio']
                   for c in e.json.loads(repaired.read_text()))
        assert 'missing.mp4' in moved.read_text()
        print('Cancelled relink, shared source repair and Save as passed')
        # Run the actual sequence player with SDL dummy devices and check cache reuse.
        import os
        make=e.tempfile.mkdtemp
        def redirect(*args,**kw):
            if not args:kw["dir"]=d
            return make(*args,**kw)
        with patch.dict(os.environ,SDL_VIDEODRIVER='dummy',SDL_AUDIODRIVER='dummy'),patch.object(e.tempfile,'mkdtemp',side_effect=redirect):
            original=e.sp.Popen
            players=[]
            def observe(args,*a,**kw):
                proc=original(args,*a,**kw)
                if args[0]=='ffplay':players.append(proc)
                return proc
            with patch.object(e.sp,'Popen',side_effect=observe):
                buttons['Play sequence'].invoke()
                with patch.object(e.mb,'showinfo') as notice:
                    root.tk.call(root.protocol('WM_DELETE_WINDOW'))
                    notice.assert_called_once()
                deadline=time.monotonic()+15
                while not players and time.monotonic()<deadline:
                    root.update()
                    time.sleep(.03)
                assert players and players[0].wait(timeout=10)==0
                canvas.event_generate('<Button-1>',x=canvas.winfo_width()*3//4,y=25)
                buttons['Play sequence'].invoke()
                assert len(players)==2 and players[1].wait(timeout=10)==0
                assert abs(float(players[1].args[3])-1.5)<.01
                print('Sequence render, cached seek and headless player exit passed')
        root.destroy()
    with patch.object(e.fd,'askopenfilenames',return_value=[src]),patch.object(e.t.Tk,'mainloop',exercise):
        e.main(Path(d)/'recovery')
    for size in ['1280:720','3840:2160']:
        out=str(Path(d)/(size.replace(':','x')+'.mp4'))
        e.render([dict(e.clip(src),end=.2)],out,size)
        assert size.encode() in e.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=width,height','-of','csv=p=0',out]).replace(b',',b':')
    print('Timeline, split, undo and output dimensions passed')

    mono=str(Path(d)/'mono.mp4')
    e.render([dict(e.clip(src),end=.25,grade={'Saturation':0})],mono,'1280:720')
    rgb=e.run(['ffmpeg','-v','error','-i',mono,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
    assert len(rgb)==1280*720*3 and max(rgb)-min(rgb)>100
    # Allow small YUV to RGB conversion rounding differences.
    assert all(max(pixel)-min(pixel)<=3 for pixel in zip(rgb[::3],rgb[1::3],rgb[2::3]))
    print('Colour dialog, saved grade and monochrome export passed')

    for rate,quality in [('25','Compact'),('30000/1001','Balanced'),('60','High')]:
        out=str(Path(d)/(quality+'.mp4'))
        e.render([dict(e.clip(src),end=1)],out,'1280:720',rate,quality)
        actual=e.run(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=r_frame_rate','-of','csv=p=0',out]).decode().strip()
        from fractions import Fraction
        assert Fraction(actual)==Fraction(rate),(actual,rate)
    print('Export settings dialog and encoded frame rates passed')
