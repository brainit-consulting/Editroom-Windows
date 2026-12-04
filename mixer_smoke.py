"""Measure the exported mix and exercise the actual timeline gestures."""
import array, math, tempfile, tkinter as tk
from pathlib import Path
import editor as e, tracks as t

def rms(path,at):
    raw=e.run(['ffmpeg','-v','error','-ss',str(at),'-i',str(path),'-t','0.12','-ac','1','-f','s16le','-'])
    samples=array.array('h',raw)
    return math.sqrt(sum(v*v for v in samples)/len(samples))

with tempfile.TemporaryDirectory(dir=e.WORKSPACE) as folder:
    d=Path(folder).resolve()
    for hz in (400,800):
        e.run(['ffmpeg','-v','error','-f','lavfi','-i',f'sine=frequency={hz}:duration=3',str(d/f'{hz}.wav')])
    e.run(['ffmpeg','-v','error','-f','lavfi','-i','color=blue:s=320x180:d=3','-i',str(d/'800.wav'),str(d/'base.mp4')])
    rows=[e.clip(str(d/'base.mp4'))]
    voice=dict(path=str(d/'800.wav'),at=0,duration=3,gain=1,bed=.1)
    song=t.make(d/'400.wav','Music',0,gain=1,solo=True,locked=True,fade_in=.8,fade_out=.8)
    other=t.make(d/'800.wav','Effects',0,gain=3)
    def render(name,*layers):
        out=d/(name+'.mp4')
        e.render(rows,str(out),'320:180','30','Compact',[voice],layers)
        return [rms(out,x) for x in (.04,1.4,2.84)]
    a,b,c=render('solo',song,other)
    assert 1900<b<2200 and max(a,c)<b*.3,(a,b,c)
    assert max(render('muted',dict(song,mute=True),other))<10
    assert render('both',song,dict(other,solo=True))[1]>2*b
    assert t.load([song],d)==[song]
    root=tk.Tk();root.geometry('800x130')
    tail=tk.Frame(root);tail.pack()
    layers=[dict(song,at=.25,duration=2,fade_in=0,fade_out=0)]
    band=t.Bands(root,rows,layers,tail,lambda i:band.draw(),lambda:0,lambda i:None,tk.StringVar(root))
    band.draw();root.update()
    w=band.canvas
    def drag(x,y,dx,dy,state):
        for ev,u,v,mask in [('Motion',x,y,0),('ButtonPress-1',x,y,state),('B1-Motion',x+dx,y+dy,state|256),('ButtonRelease-1',x+dx,y+dy,state)]:
            w.event_generate('<'+ev+'>',x=u,y=v,state=mask)
            root.update()
    drag(200,18,55,0,0)
    assert layers[0]['at']==.25
    band.toggle('locked')
    drag(280,18,0,25,0x20000)
    assert layers[0]['gain']==.75,layers
    drag(round(.25*band.scale)+2,18,64,0,1)
    assert .2<layers[0]['fade_in']<.3,layers
    x,y=w.coords(w.find_withtag('switch_mute')[-1])
    drag(int(x),int(y),0,0,0)
    assert layers[0]['mute']
    band.toggle('solo');assert not layers[0].get('solo')
    root.destroy()
    print('Measured solo, multiple solos, mute, fades, project reload, lock and timeline gestures passed')
