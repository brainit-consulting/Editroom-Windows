"""Exercise real cutaway timing, framing, monitor graph and audio with synthetic footage."""
import array, math, tempfile
from pathlib import Path
import editor as e, tracks

def ff(*args):
    return e.run(['ffmpeg','-v','error',*map(str,args)])

def check():
    with tempfile.TemporaryDirectory() as folder:
        d=Path(folder)
        main,cut,out,logo=[d/n for n in ('main.mp4','cut.mp4','out.mp4','logo.png')]
        for path,video,hz in [(main,'color=blue:s=320x180:r=30:d=4',330),(cut,"color=red:s=160x240:r=24:d=3,drawbox=color=lime:t=fill:enable='gte(t,1.5)'",880)]:
            ff('-f','lavfi','-i',video,'-f','lavfi','-i',f'sine=f={hz}:d=4','-shortest','-c:v','libx264','-pix_fmt','yuv420p',path)
        ff('-f','lavfi','-i','color=white:s=80x40','-frames:v',1,logo)
        rows=[e.clip(str(main))]
        layer=tracks.make(cut,'B-roll',1,trim=1,duration=1)
        title=tracks.make(logo,'Overlay',1,duration=1,width=20,x=0,y=0)
        assert layer['gain']==0 and tracks.load([layer],d)==[layer]
        def render(*items):
            e.render(rows,out,'320:180','30','Compact',(),items)
            assert abs(e.clip(str(out))['end']-4)<.045
        def pixels(t):return ff('-ss',t,'-i',out,'-frames:v',1,'-pix_fmt','rgb24','-f','rawvideo','-')
        def rgb(data,x=160,y=90):
            i=3*(320*y+x);return tuple(data[i:i+3])
        def color(data,channel):
            v=rgb(data);assert v[channel]>200 and sum(v)-v[channel]<70,v
        def level():
            samples=array.array('h',ff('-ss',1.2,'-i',out,'-t','0.3','-ac',1,'-f','s16le','-'))
            return math.sqrt(sum(x*x for x in samples)/len(samples))
        render(title,layer)
        for t,ch in [(.95,2),(1,0),(1.25,0),(1.75,1),(2,2),(3,2)]:color(pixels(t),ch)
        assert min(rgb(pixels(1.2),8,8))>220
        base=level();assert base>100
        for elapsed,ch in [(.2,0),(.75,1)]:
            args,graph,video=tracks.composite('[0:v]',[dict(layer,elapsed=elapsed)],'320:180',1,True)
            color(ff('-i',main,*args,'-filter_complex',';'.join(graph),'-map',video,'-frames:v',1,'-pix_fmt','rgb24','-f','rawvideo','-'),ch)
        inset=dict(layer,framing='Original shape',width=25,x=0,y=0,gain=1)
        out=d/'inset.mp4'
        render(inset)
        color(pixels(1.2),2);assert rgb(pixels(1.2),10,10)[0]>200
        assert level()>base*1.2
        out=d/'stack.mp4'
        render(dict(layer,at=2,trim=0,duration=3),dict(layer,at=2.5,trim=1.6,duration=.5))
        color(pixels(2.25),0)
        color(pixels(2.75),1)
        color(pixels(3.15),0)
        # Inspect a cyan automatic inset and its transparent rounded corner.
        out=d/'cyan.mp4'
        framed=dict(layer,width=60,x=0,y=0,thickness=6,radius=20)
        render(framed)
        frame=pixels(1.2)
        r,g,b=rgb(frame,96,4)
        assert g>140 and b>140 and r<110,(r,g,b)
        assert rgb(frame,1,1)[2]>180
        assert rgb(pixels(1.8),90,55)[1]>180
        out=d/'custom.mp4'
        render(dict(framed,border_color='#FFFF00',radius=0))
        r,g,b=rgb(pixels(1.2),95,4)
        assert r>150 and g>150 and b<110,(r,g,b)
        legacy={k:v for k,v in framed.items() if k not in ('border','border_color','thickness','radius')}
        assert tracks.load([legacy],d)[0]['border']=='Off'
        out=d/'off.mp4'
        render(dict(framed,border='Off'))
        assert rgb(pixels(1.2),95,4)[0]>180
        for bad in [dict(layer,border_color='invalid'),dict(layer,radius=51),dict(layer,trim=3),dict(layer,path=logo),dict(layer,opacity=2)]:
            try:tracks.make(**bad)
            except ValueError:continue
            raise AssertionError(bad)
        print('B-roll timing, moving preview, title priority, portrait inset, original and optional audio passed')

if __name__=='__main__':check()
