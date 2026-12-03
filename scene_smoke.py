import tempfile,json
from pathlib import Path
import editor as e,scenes,transitions

def probe(file):
    return json.loads(e.run(['ffprobe','-v','error','-show_streams','-of','json',str(file)]))['streams']

with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    clips=[]
    for color in ('red','blue','green'):
        path=str(d/(color+'.mp4'))
        e.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color={color}:s=320x180:d=1:r=30',path])
        clips.append(e.clip(path))
    scenes.identify(clips)
    sound=str(d/'voice.wav')
    e.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=.4'.replace('=.4','=0.4'),sound])
    def fake(text,voice,speed):
        return dict(path=sound,duration=.4,text=text,voice=voice,speed=speed)
    voices=scenes.plan(clips,[],{0:('Hello',.2)},'test',1,.3,{},fake)
    assert not scenes.sync(clips[::-1],voices) and voices[0]['at']==2.2
    assert scenes.sync(clips[1:],voices)
    assert not scenes.sync(clips,voices)
    try:scenes.plan(clips,[],{0:('Too long',.7)},'test',1,.3,{},fake)
    except ValueError:pass
    else:raise AssertionError('Overrun accepted')
    for effect in list(transitions.LABEL)[1:]:
        clips[0]['transition']=transitions.spec(effect,.6)
        out=str(d/(effect+'.mp4'))
        e.render(clips,out,'320:180',voices=voices)
        video,audio=probe(out)
        assert int(video['nb_frames'])==90 and abs(float(audio['duration'])-3)<.02,(effect,video['nb_frames'])
        pixels=e.run(['ffmpeg','-v','error','-ss','1','-i',out,'-frames:v','1','-vf','scale=1:1','-pix_fmt','rgb24','-f','rawvideo','-'])
        if effect=='fade':assert pixels[0]>80 and pixels[2]>80,pixels
        print(effect,list(pixels),flush=True)
    clips[1]['transition']=transitions.spec('slideleft',.35)
    for rate in ('25','30000/1001','60'):
        out=str(d/(rate.replace('/','-')+'.mp4'))
        e.render(clips,out,'320:180',rate,voices=voices)
        video,audio=probe(out)
        assert abs(float(video['duration'])-3)<.03 and abs(float(audio['duration'])-3)<.03
    print('Transition duration, narration and clip timing checks passed')
