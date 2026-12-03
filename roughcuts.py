"""Source-time suggestions. No edits or network requests during analysis."""
from copy import deepcopy
import math,re,subprocess as sp
from pathlib import Path

def number(value,low,high):
    n=float(value)
    if not math.isfinite(n) or not low<=n<=high:
        raise ValueError(f'Enter a number between {low:g} and {high:g}.')
    return n

def merge(ranges):
    out=[]
    for a,b in sorted(ranges):
        if b<=a:continue
        if out and a<=out[-1][1]+.001:out[-1]=(out[-1][0],max(out[-1][1],b))
        else:out.append((a,b))
    return out

def subtract(ranges,gaps):
    for a,b in merge(gaps):
        ranges=[piece for lo,hi in ranges for piece in ((lo,min(a,hi)),(max(b,lo),hi)) if piece[1]-piece[0]>=.08]
    return ranges

def quiet(c,threshold,duration):
    args=['ffmpeg','-nostdin','-hide_banner','-nostats','-ss',str(c['start']),'-i',c['path'],
          '-t',str(c['end']-c['start']),'-map','0:a:0','-af',
          f"atrim=duration={c['end']-c['start']},asetpts=PTS-STARTPTS,silencedetect=noise={threshold}dB:d={duration}",
          '-f','null','-']
    result=sp.run(args,stdout=sp.DEVNULL,stderr=sp.PIPE,creationflags=sp.CREATE_NO_WINDOW)
    if result.returncode:raise ValueError('Audio analysis failed for '+Path(c['path']).name)
    gaps=[];start=None
    for kind,n in re.findall(r'silence_(start|end): ([-+.0-9eE]+)',result.stderr.decode(errors='replace')):
        if kind=='start':start=float(n)
        elif start is not None:
            gaps.append((c['start']+start+.15,c['start']+float(n)-.15));start=None
    return gaps

def suggest(rows,mode='markers',before=5,after=3,target=0,threshold=-38,pause=.8):
    if mode not in ('markers','sound','both'):raise ValueError('Choose markers, sound or both.')
    before=number(before,0,600);after=number(after,0,600)
    target=number(target,0,86400);threshold=number(threshold,-90,-5);pause=number(pause,.35,60)
    if mode!='sound' and before+after<.1:raise ValueError('Allow at least 0.1 seconds around each marker.')
    groups=[]
    for i,c in enumerate(rows):
        lo,hi=c['start'],c['end']
        marks=[m for m in c.get('highlights',[]) if lo<=m<hi]
        ranges=[(lo,hi)] if mode=='sound' else merge((max(lo,m-before),min(hi,m+after)) for m in marks)
        if ranges and mode!='markers' and c.get('audio'):
            gaps=quiet(c,threshold,pause)
            if mode=='both':gaps=subtract(gaps,[(m-.2,m+.2) for m in marks])
            ranges=subtract(ranges,gaps)
        for a,b in ranges:
            if b-a>=.08:groups.append((i,a,b,[m for m in marks if a<=m<b]))
    if not groups:raise ValueError('No usable ranges. Check markers or try a lower silence threshold. Silent footage without an audio track is retained in sound mode.')
    total=sum(b-a for _,a,b,_ in groups)
    result=[]
    for i,a,b,marks in groups:
        length=(b-a)*min(1,target/total) if target else b-a
        if length<.08:raise ValueError('Increase the target duration or use fewer suggestions.')
        center=sum(marks)/len(marks) if marks else (a+b)/2
        start=max(a,min(b-length,center-length/2))
        result.append(dict(index=i,start=start,end=start+length,keep=True))
    return result

def assemble(rows,items):
    clips=[]
    for item in items:
        if not item['keep']:continue
        c=deepcopy(rows[item['index']])
        a=number(item['start'],c['start'],c['end'])
        b=number(item['end'],c['start'],c['end'])
        if b-a<.07999:raise ValueError('Each kept range needs at least 0.08 seconds.')
        c.update(start=a,end=b)
        for key in ('id','transition','fade_in','fade_out'):c.pop(key,None)
        clips.append(c)
    if not clips:raise ValueError('Keep at least one suggestion.')
    return clips
