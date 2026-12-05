"""Visual transforms shared by the canvas, movie export and reviewed agent edits."""
import math
from copy import deepcopy

CURVES=('Linear','Ease in','Ease out','Smooth')
LIMITS=((0,100),(-200,300),(-200,300),(5,500),(-1080,1080),(0,100))
FIELDS=('Time %','Centre X %','Centre Y %','Scale %','Angle °','Opacity %')

def validate(keys,curve='Linear'):
    if curve not in CURVES:raise ValueError('Choose a motion curve.')
    if not isinstance(keys,list) or not 2<=len(keys)<=64:raise ValueError('Use 2 to 64 motion keys.')
    last=-1
    for row in keys:
        if not isinstance(row,list) or len(row)!=6:raise ValueError('Each motion key needs six numbers.')
        for label,v,(lo,hi) in zip(FIELDS,row,LIMITS):
            if type(v) not in (int,float) or not lo<=v<=hi:raise ValueError(f'{label} must be between {lo} and {hi}.')
        if row[0]<=last:raise ValueError('Key times must increase.')
        last=row[0]
    if keys[0][0]!=0 or last!=100:raise ValueError('Keep keys at 0 and 100 percent.')
    return dict(transforms=deepcopy(keys),curve=curve)

def check(c):
    if 'transforms' in c:validate(c['transforms'],c.get('curve','Linear'))
    elif 'curve' in c:raise ValueError('Supply motion keys with the curve.')

def ease(t,curve):
    return {'Linear':t,'Ease in':t*t,'Ease out':t*(2-t),'Smooth':t*t*(3-2*t)}[curve]

def sample(keys,t,curve):
    t=max(0,min(100,t))
    for a,b in zip(keys,keys[1:]):
        if t<=b[0]:
            f=ease((t-a[0])/(b[0]-a[0]),curve)
            return [t]+[x+(y-x)*f for x,y in zip(a[1:],b[1:])]

def split(c,left,right,fraction):
    if 'transforms' not in c:return
    keys=c['transforms'];curve=c.get('curve','Linear')
    cut=100*fraction
    for part,lo,hi in ((left,0,cut),(right,cut,100)):
        times=[lo]+[k[0] for k in keys if lo<k[0]<hi]+[hi]
        part['transforms']=[[100*(t-lo)/(hi-lo),*sample(keys,t,curve)[1:]] for t in times]
        part['transforms'][-1][0]=100

def expression(keys,j,curve,time):
    if isinstance(time,(float,int)):return str(sample(keys,time,curve)[j])
    if all(k[j]==keys[0][j] for k in keys):return str(keys[0][j])
    steps=[f'st(0,clip({time},0,100))',f'st(1,{keys[0][j]})']
    for a,b in zip(keys,keys[1:]):
        f={'Linear':'ld(2)','Ease in':'ld(2)^2','Ease out':'ld(2)*(2-ld(2))','Smooth':'ld(2)^2*(3-2*ld(2))'}[curve]
        steps.extend([f'st(2,clip((ld(0)-{a[0]})/{b[0]-a[0]},0,1))',f'st(1,ld(1)+({b[j]-a[j]})*{f})'])
    return '('+';'.join(steps+['ld(1)'])+')'

def transform(c,size,fps,duration,instant=None,tag='main'):
    """Project padded corners once per frame. Transparent outer pixels prevent edge smearing."""
    check(c)
    w,h=map(int,size.split(':'))
    def expr(j,n):
        time=instant if instant is not None else f'{n}*100/({fps})/{duration}'
        return expression(c['transforms'],j,c.get('curve','Linear'),time)
    x,y,s,r=[expr(j,'on') for j in range(1,5)]
    corners=[]
    for dx,dy in [(-1,-1),(1,-1),(-1,1),(1,1)]:
        corners.extend([f"'2+{w}*({x})/100+({s})/200*({dx}*W*cos(({r})*PI/180)-({dy})*H*sin(({r})*PI/180))'",
                        f"'2+{h}*({y})/100+({s})/200*({dx}*W*sin(({r})*PI/180)+({dy})*H*cos(({r})*PI/180))'"])
    chain=f'format=rgba,pad={w+4}:{h+4}:(ow-iw)/2:(oh-ih)/2:color=black@0,format=gbrap,perspective='+':'.join(corners)+f':sense=destination:eval=frame,crop={w}:{h}:2:2'
    if any(k[5]!=100 for k in c['transforms']):
        opacity=expr(5,'N')
        chain+=f",split=3[{tag}rgb][{tag}a][{tag}f];[{tag}a]alphaextract[{tag}mask];[{tag}f]scale=2:2,format=gray,geq=lum='255*({opacity})/100',scale={w}:{h}:flags=neighbor[{tag}fade];[{tag}mask][{tag}fade]blend=all_mode=multiply[{tag}alpha];[{tag}rgb][{tag}alpha]alphamerge"
    return chain

def picture(c,size,fps,instant=None):
    if 'transforms' not in c:return ''
    effect=transform(c,size,fps,c['end']-c['start'],instant)
    return ',split[bg][fg];[bg]drawbox=color=black:t=fill[black];[fg]'+effect+'[moving];[black][moving]overlay=shortest=1'

def presets(x,y):
    a=[0,x,y,100,0,100]
    return {'Hold':[a,[100,*a[1:]]],
            'Cinematic push-in':[a,[100,x,y,125,0,100]],
            'Slow pan':[[0,x+8,y,120,0,100],[100,x-8,y,120,0,100]],
            'Slide in':[[0,-55,y,100,0,0],[30,x,y,100,0,100],[100,x,y,100,0,100]],
            'Inset to full frame':[[0,80,77,32,0,100],[35,80,77,32,0,100],[100,50,50,100,0,100]],
            'Fade and turn':[[0,x,y,70,-15,0],[100,x,y,100,0,100]]}

def diamonds(canvas,c,x,width,y,tag=()):
    for k in c.get('transforms',[]):
        p=x+width*k[0]/100
        canvas.create_polygon(p,y-4,p+4,y,p,y+4,p-4,y,fill='#ffdf87',outline='#392711',tags=tag)
