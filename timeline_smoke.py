"""Exercise actual band gestures and source continuity without personal media."""
import tkinter as tk
from unittest.mock import patch
import tracks as t
import helpguide

audio=dict(kind='Music',at=1.,duration=4.,trim=2.,fade_in=.3,fade_out=.5)
a,b=t.divide(audio,3.)
assert (a['fade_out'],b['fade_in'],b['trim'])==(0,0,4)
try:t.divide(audio,1.1)
except ValueError:pass
else:raise AssertionError('Split inside fade accepted')
cue=t.tutorial.make(1)
assert t.adjust(dict(cue,binding={}), 'right',5)['travel']==2*cue['travel']
assert 'binding' not in t.adjust(dict(cue,binding={}), 'move',2)

root=tk.Tk()
root.geometry('800x160')
tail=tk.Frame(root)
tail.pack()
rows=[dict(start=0,end=4),dict(start=0,end=4)]
layers=[t.make(helpguide.MEDIA/'Morning.mp4','B-roll',1,duration=2)]
changes=[]
def refresh(i):
    changes.append(layers.copy())
    bands.draw()
bands=t.Bands(root,rows,layers,tail,refresh,lambda:0,lambda i:None,tk.StringVar(root))
bands.point=lambda:2
bands.draw()
root.update()
w=bands.canvas
def event(name,sec,state=0):
    w.event_generate(name,x=round(sec*bands.scale),y=16 if len(layers)==1 else 50,state=state)
    root.update()
def drag(a,b,state=0):
    event('<Motion>',a)
    event('<ButtonPress-1>',a)
    event('<B1-Motion>',b,256+state)
    event('<ButtonRelease-1>',b,state)
drag(1.02,1.52)
assert abs(layers[0]['trim']-.5)<.01,changes
bands.action('split')
assert len(layers)==2 and abs(layers[1]['trim']-1)<.001
bands.action('copy')
assert len(layers)==3
bands.action('remove')
assert len(layers)==2
drag(2.5,3.46)
assert abs(layers[1]['at']-3)<.001,changes
drag(3.5,3.55,4)
assert layers[1]['at']>3.04
bands.action('move',.04)
assert layers[1]['at']>3.08
root.destroy()
print('Trim, split, copy, remove, magnetic placement, Ctrl override and nudge passed')

