"""Small toolbar symbols in a 24-unit square. Paths are drawn at the current display scale."""
import math

paths={
 'Undo':[[9,4,3,10,9,16],[4,10,14,10,17,11,19,13,20,16,20,20]],
 'Open project':[[2,19,2,5,9,5,12,8,19,8,19,10],[2,19,6,11,22,11,18,19,2,19]],
 'Save as':[[4,3,16,3,20,7,20,21,4,21,4,3],[8,3,8,9,15,9,15,3],[8,21,8,14,16,14,16,21]],
 'Play clip':[[6,3,20,12,6,21,6,3]],
 'Split':[[8,15,20,3],[8,9,20,21]],
 'Duplicate':[[9,8,20,8,20,21,9,21,9,8],[5,16,4,16,4,3,15,3,15,4]],
 'Remove':[[3,6,21,6],[9,6,9,3,15,3,15,6],[6,7,7,21,17,21,18,7],[10,10,10,17],[14,10,14,17]],
 'Up':[[4,12,12,4,20,12],[12,4,12,21]],
}
paths['Redo']=[[24-v if i%2==0 else v for i,v in enumerate(line)] for line in paths['Undo']]
paths['Down']=[[24-v if i%2 else v for i,v in enumerate(line)] for line in paths['Up']]
for cy in (6,18):
    paths['Split'].append([v for i in range(17) for v in
        (6+3.2*math.cos(i*math.pi/8),cy+3.2*math.sin(i*math.pi/8))])

def stamp(image,name,state,dark=False):
    size=min(image.width()-12,image.height()-13)
    shift=2 if state=='pressed' else 0
    left=(image.width()-4-size)//2+shift
    top=(image.height()-5-size)//2+shift
    ink=(93,112,114) if state=='disabled' else (17,43,52)
    if dark:ink=(120,139,158) if state=='disabled' else (221,237,248)
    if name=='Remove' and state=='hover':ink=(255,144,144) if dark else (176,40,48)
    coverage={}
    for line in paths[name]:
        points=[(x*size/24,y*size/24) for x,y in zip(line[::2],line[1::2])]
        for (x,y),(u,v) in zip(points,points[1:]):
            dx,dy=u-x,v-y
            radius=size/21
            for j in range(int(min(y,v)-radius-1),int(max(y,v)+radius+2)):
                for i in range(int(min(x,u)-radius-1),int(max(x,u)+radius+2)):
                    a,b=i+.5-x,j+.5-y
                    t=max(0,min(1,(a*dx+b*dy)/(dx*dx+dy*dy)))
                    alpha=min(1,radius+.5-math.hypot(a-t*dx,b-t*dy))
                    if alpha>coverage.get((i,j),0):coverage[i,j]=alpha
    for (i,j),alpha in coverage.items():
        x,y=left+i,top+j
        rgb=tuple(round(a*alpha+b*(1-alpha)) for a,b in zip(ink,image.get(x,y)))
        image.put('#%02x%02x%02x'%rgb,(x,y))
