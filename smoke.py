import tempfile
from pathlib import Path
import editor as e
with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
    p=str(Path(d)/'tone.mp4')
    q=str(Path(d)/'result.mp4')
    e.run(['ffmpeg','-f','lavfi','-i','testsrc2=d=2','-f','lavfi','-i','sine=duration=2',p])
    c=e.clip(p)
    e.render([dict(c,end=1),dict(c,start=1,volume=0)],q)
    assert abs(e.clip(q)['end']-2)<.1
    def peak(s):
        return max(e.run(['ffmpeg','-v','error','-ss',s,'-i',q,'-t','0.3','-f','u8','-']))
    assert peak('0.3')>130 and peak('1.5')<=129
    print('Audio and mute passed')
    faded=str(Path(d)/'faded.mp4')
    e.render([dict(c,fade_in=.8,fade_out=.8)],faded,'1280:720')
    def level(second,audio):
        args=['-f','u8','-'] if audio else ['-vf','scale=1:1','-pix_fmt','gray','-f','rawvideo','-']
        data=e.run(['ffmpeg','-v','error','-ss',str(second),'-i',faded,'-t','0.08',*args])
        return max(abs(v-128) for v in data) if audio else max(data)
    for audio in (True,False):
        middle=level(1,audio)
        assert middle>0 and max(level(0,audio),level(1.9,audio))<middle*.4
    print('Rendered picture and sound fades passed')
    # Twelve non-frame-aligned cuts must stay on the same output clock.
    cuts=str(Path(d)/'cuts.mp4')
    e.render([dict(c,end=.117) for _ in range(12)],cuts,'1280:720','30000/1001')
    streams=e.json.loads(e.run(['ffprobe','-v','error','-show_streams','-of','json',cuts]))['streams']
    video,audio=streams
    expected=42*1001/30000
    print('Cut sequence',video['nb_frames'],video['duration'],audio['duration'])
    assert int(video['nb_frames'])==42
    assert all(abs(float(stream['duration'])-expected)<.01 for stream in streams)

    protected=Path(d)/'existing.mp4'
    protected.write_bytes(b'original')
    try:
        e.render([dict(c,end=.2)],str(protected),'1280:720')
    except FileExistsError:
        pass
    else:
        raise AssertionError('Existing output must survive')
    assert protected.read_bytes()==b'original'
    print('Existing export preserved')
