"""Exercise both recorder audio callbacks and the real FFmpeg mix without a microphone."""
import array,math,subprocess as sp,tempfile,time
from unittest.mock import patch,Mock
from pathlib import Path
import recording as r

def check():
    callbacks=[]
    host=Mock()
    info=dict(index=0,maxInputChannels=1,defaultSampleRate=48000)
    host.get_default_wasapi_loopback.return_value=info
    host.get_default_input_device_info.return_value=info
    def stream(**kwargs):
        callbacks.append(kwargs['stream_callback'])
        return Mock()
    host.open.side_effect=stream
    with tempfile.TemporaryDirectory() as d,patch('pyaudiowpatch.PyAudio',return_value=host):
        take=r.Take(d,('hwnd',1),system=True,mic=True)
        take.src='testsrc2=size=320x180:rate=30,realtime'
        take.start()
        try:
            for i in range(100):
                for freq,callback in zip((440,880),callbacks):
                    samples=array.array('h',(int(9000*math.sin(2*math.pi*freq*(i*960+j)/48000)) for j in range(960)))
                    callback(samples.tobytes(),960,None,0)
                time.sleep(.02)
            assert all(take.audio.levels.values())
        finally:take.pause()
        path=take.finish()
        pcm=array.array('h',sp.check_output(['ffmpeg','-v','error','-i',str(path),'-vn','-ac','1','-ar','48000','-f','s16le','pipe:1']))
        assert len(pcm)>48000
        for freq in (440,880):
            power=sum(sum(v*f(2*math.pi*freq*j/48000) for j,v in enumerate(pcm[24000:33600]))**2 for f in (math.sin,math.cos))
            assert power>1e12,(freq,power)
        print('Both synthetic audio sources survived callback, mix, MP4 and decode.')
if __name__=='__main__':check()

