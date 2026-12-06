"""Lucide 1.88.0 masks. Rasterise once at high resolution, resample at display scale."""
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageTk

paths={'Undo':'undo-2','Redo':'redo-2','Open project':'folder-open','Save as':'save',
       'Play clip':'play','Split':'scissors','Duplicate':'copy','Remove':'trash-2',
       'Up':'arrow-up','Down':'arrow-down'}
tiles={'Looks':'aperture','Motion':'move','Titles':'type','Captions':'captions','Tracks':'layers',
       'Scripts':'scroll-text','Narration':'mic','Colour':'palette','Fades':'audio-lines','Transitions':'blend'}
folder=Path(__file__).resolve().parent/'guide'/'icons'

@lru_cache(maxsize=80)
def mask(name,size):
    with Image.open(folder/((paths|tiles)[name]+'.png')) as source:
        return source.getchannel('A').resize((size,size),Image.Resampling.LANCZOS)

def stamp(image,name,state,dark=False):
    size=image.height()-18 if name in tiles else min(image.width()-13,image.height()-14)
    shift=2 if state=='pressed' else 0
    ink='#f6f7f2' if dark else '#142027'
    if state=='disabled':ink='#89919a'
    elif state in ('hover','focus'):ink='#ff9494' if name=='Remove' else '#d6ff54' if dark else '#294503'
    base=ImageTk.getimage(image)
    x=(9 if name in tiles else (image.width()-4-size)//2)+shift
    y=(image.height()-5-size)//2+shift
    base.paste(ink,(x,y,x+size,y+size),mask(name,size))
    import io
    data=io.BytesIO()
    base.save(data,format='PNG')
    image.configure(data=data.getvalue(),format='png')
