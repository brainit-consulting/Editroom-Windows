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
