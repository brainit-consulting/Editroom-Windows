"""Synthetic input exercises My Voice without opening a real microphone."""
import array
import sys
import tempfile
import tkinter as tk
from pathlib import Path
from unittest.mock import patch, Mock
import personal_voice as pv


class Host:
    def terminate(self):pass
    def get_device_count(self):return 1
    def get_host_api_info_by_type(self,_):return dict(index=1,defaultInputDevice=0)
    def get_device_info_by_index(self,i):
        return dict(index=i,hostApi=1,maxInputChannels=1,name='Example microphone',defaultSampleRate=48000)
    def open(self,**kw):
        data=array.array('h',[4200,-4200]*24000).tobytes()
        kw['stream_callback'](data,48000,None,0)
        return Mock()


def check():
    import pyaudiowpatch as pa
    with tempfile.TemporaryDirectory() as tmp,patch.object(pa,'PyAudio',Host):
        root=tk.Tk()
        errors=[]
        root.report_callback_exception=lambda *a:errors.append(a[1])
        root.update()
        folder=Path(tmp)/'private'
        s=pv.Studio(root,folder)
        root.update()
        assert s.record.instate(['disabled']) and 'Test A' not in str(s.lines)
        try:pv.Studio(root,folder)
        except RuntimeError:pass
        else:raise AssertionError('second writer')
        s.permission.set(True)
        s.state()
        s.record.invoke()
        root.update()
        assert s.capture and s.meter['value']>0
        s.stop.invoke()
        root.update()
        assert len(s.rows)==1 and s.current['seconds']==1
        import time
        original=s.current
        with patch('word_timing.recognize',return_value=[('Draft',0)]):
            for accept in (False,True):
                with patch.object(pv.messagebox,'askyesno',return_value=accept):
                    s.draft.invoke()
                    limit=time.monotonic()+5
                    while s.working and time.monotonic()<limit:
                        root.update()
                        time.sleep(.02)
                    assert not s.working and (s.current['text']=='Draft')==accept
        with patch.object(pv.messagebox,'showinfo') as info:
            s.readiness()
            assert '0 of 15' in info.call_args.args[1]
        with patch.object(pv.messagebox,'askyesno',return_value=True):
            s.levels()
            assert abs(s.current['peak']+9)<.1 and s.current['id']!=original['id']
            s.delete()
        assert s.current['id']==original['id']
        copy=Path(tmp)/'copy.wav'
        with patch.object(pv.filedialog,'asksaveasfilename',return_value=str(copy)):s.export()
        assert copy.exists()
        for value,warning in [(0,'Very quiet'),(32767,'Possible clipping')]:
            sample=Path(tmp)/'level.wav'
            with pv.wave.open(str(sample),'wb') as w:
                w.setparams((1,2,8000,0,'NONE',''))
                w.writeframes(array.array('h',[value]*24000).tobytes())
            assert warning in ' '.join(pv.inspect(sample)['warnings'])
        assert 'Room sounds loud' in ' '.join(pv.inspect(sample,True)['warnings'])
        assert not any('Test A' in key or 'Test B' in key for key in s.lines)
        assert 'Welcome / conversational' in s.lines
        try:s.lib.add(copy,s.name,'no consent',False)
        except ValueError:pass
        else:raise AssertionError('permission required')
        with patch.object(pv.filedialog,'askopenfilename',return_value=str(copy)):s.load.invoke()
        assert len(s.rows)==2
        s.text.delete('1.0','end')
        s.text.insert('1.0','Exact words')
        s.prefer()
        assert s.current['preferred']
        s.next()
        s.close()
        s=pv.Studio(root,folder)
        assert not s.permission.get() and s.current['text']=='Exact words'
        s.list.selection_clear(0,'end')
        s.list.selection_set(0)
        s.select()
        s.prefer()
        assert [r['preferred'] for r in s.rows]==[True,False]
        with patch.object(pv.messagebox,'askyesno',return_value=True):s.delete()
        assert len(s.lib.rows)==1 and copy.exists()
        s.close()
        root.destroy()
        assert not errors,errors
        print('Consent, capture callback, WAV import/export, persistence, transcript, favourites, lock and deletion passed')


if __name__=='__main__':check()
