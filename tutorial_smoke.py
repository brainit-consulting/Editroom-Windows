import editor as e,tutorial as t,tracks,tempfile,subprocess as sp
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
 p=Path(tmp);e.WORKSPACE=p
 src=p/'blue.mp4';out=p/'out.mp4'
 sp.check_call(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=blue:s=640x360:d=3','-c:v','libx264',str(src)])
 cue=t.make(.5,x=65,y=40,zoom=1.4,label='Split clip')
 assert tracks.load([cue],p)==[cue]
 e.render([e.clip(str(src))],out,'640:360',layers=[cue])
 def frame(at):
  return sp.check_output(['ffmpeg','-loglevel','error','-ss',str(at),'-i',str(out),'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
 for at in (.2,1.55,2.8):
  data=frame(at);assert len(data)==640*360*3
  bright=sum(x>200 for x in data[::3])
  assert (bright>50)==(at==1.55),(at,bright)
 # A full-range JPEG after a cutaway used to stall the long lesson export.
 photo=p/'end.jpg'
 sp.check_call(['ffmpeg','-loglevel','error','-i',str(src),'-frames:v','1',str(photo)])
 inset=tracks.make(str(src),'B-roll',.4,duration=1,width=30)
 mixed=p/'mixed.mp4'
 original=e.run
 e.run=lambda args:sp.check_output(args,stderr=sp.STDOUT,timeout=60)
 try:e.render([e.clip(str(src)),dict(e.clip(str(photo)),end=1)],mixed,'640:360',layers=[cue,inset])
 finally:e.run=original
 count=int(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0',str(mixed)]))
 assert count==120,count
 print('Tutorial export passed')
