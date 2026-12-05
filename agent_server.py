"""Run as a local stdio MCP server, or explicitly select loopback HTTP."""
import os,sys
from typing import Literal
from pydantic import BaseModel,Field
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations,ImageContent
import bridge

server=FastMCP('ReelChisel',host='127.0.0.1',port=8765,stateless_http=True,json_response=True)

class Edit(BaseModel):
    look:dict|None=Field(None,description='Replace cinematic settings for Picture or B-roll. Empty object clears. Whole numbers temperature -100..100, contrast 25..200 and saturation 0..200 (both neutral 100), vignette/grain/shake 0..100, speed 1..10. Optional aspect Original, 2.39:1, 2.00:1, 1.85:1, 4:3 or 1:1.')
    transforms:list[list[float]]|None=Field(None,max_length=64,description='Ordered [time %, centre X %, centre Y %, relative scale %, clockwise degrees, opacity %]. First time 0, last 100. Picture, Overlay or B-roll only.')
    curve:Literal['Linear','Ease in','Ease out','Smooth']|None=None
    action:Literal['look','animate','trim','split','move','duplicate','remove','volume','colour','fades','transition','photo']
    clip:int=Field(ge=1,description='One-based position after all previous operations')
    start:float|None=None
    end:float|None=None
    at:float|None=Field(None,description='Split at this source second')
    destination:int|None=None
    effect:str|None=Field(None,description='Outgoing transition. Omit to cut. Options fade, fadeblack, fadewhite, dissolve, wipeleft, wiperight, wipeup, wipedown, slideleft, slideright, slideup, slidedown, circleopen, circleclose, vertopen, zoomin, pixelize, radial, smoothleft.')
    seconds:float|None=Field(None,ge=.04,le=86400,description="Photo duration or transition length (maximum 5 for transitions)")
    motion:Literal["Still","Zoom in","Zoom out","Pan left","Pan right"]|None=None
    volume:float|None=None
    brightness:float|None=None
    contrast:float|None=None
    saturation:float|None=None
    fade_in:float|None=None
    fade_out:float|None=None

@server.tool(annotations=ToolAnnotations(readOnlyHint=True,openWorldHint=False))
def inspect_timeline()->dict:
    """Read current revision and ordered clips, names, source seconds, volume, colour and fades."""
    return bridge.request('inspect')

@server.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=True,openWorldHint=False))
def edit_timeline(revision:str,edits:list[Edit])->dict:
    """Propose up to 40 sequential edits to the inspected revision. User must approve in ReelChisel. One undo reverses the batch. Use action look with a look object for cinematic effects. Use animate with transforms and optional curve for picture motion. Empty transforms remove animation. Key times are percentages. Trim and split times are source seconds. Trim shortens within existing bounds. Move uses a one-based destination."""
    return bridge.request('edit',revision=revision,edits=[e.model_dump(exclude_none=True) for e in edits])

@server.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False))
def propose_narration(revision:str,text:str,at:float=0,speed:float=1,voice:str='')->dict:
    """Open an approved script draft in Narration Studio at a sequence second. The user chooses the local voice, generates, listens and places it. Close Studio before further tool calls."""
    if not 0<=at<=86400 or not .5<=speed<=2 or not 1<=len(text.strip())<=5000:
        raise ValueError('Check start, speed and script length')
    return bridge.request('narrate',revision=revision,text=text,at=at,speed=speed,voice=voice)

class Sample(BaseModel):
    clip:int=Field(ge=1)
    fraction:float=Field(ge=0,lt=1,description='Relative position within the trimmed clip')

class Line(BaseModel):
    clip:int=Field(ge=1)
    text:str=Field(min_length=1,max_length=5000)
    offset:float=Field(default=.15,ge=0,description='Seconds after the start of this clip')

@server.tool(annotations=ToolAnnotations(readOnlyHint=True,openWorldHint=False))
def sample_frames(revision:str,samples:list[Sample])->list[ImageContent]:
    """With explicit editor approval, return up to eight reduced source images in request order. Sample early, middle and late to understand action. Do not infer unseen events or sound."""
    result=bridge.request('frames',revision=revision,samples=[s.model_dump() for s in samples])
    if 'error' in result:raise ValueError(result['error'])
    return [ImageContent(type='image',mimeType='image/jpeg',data=image) for image in result['images']]

@server.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False))
def propose_scene_scripts(revision:str,lines:list[Line])->dict:
    """Review a whole movie in one batch. Inspect and sample visuals first. Write concise lines matching the action, roughly two words per available second. Set offsets to visual cues. Skip existing narration and intentional silence. User reviews, generates and fits locally."""
    return bridge.request('scripts',revision=revision,lines=[line.model_dump() for line in lines])

class Placement(BaseModel):
    kind:Literal['Picture','B-roll','Overlay','Music','Effects','Tutorial','Title','Caption']
    text:str|None=Field(None,max_length=2000)
    look:dict|None=Field(None,description='Replace cinematic settings for Picture or B-roll. Empty object clears. Whole numbers temperature -100..100, contrast 25..200 and saturation 0..200 (both neutral 100), vignette/grain/shake 0..100, speed 1..10. Optional aspect Original, 2.39:1, 2.00:1, 1.85:1, 4:3 or 1:1.')
    transforms:list[list[float]]|None=Field(None,max_length=64,description='Ordered [time %, centre X %, centre Y %, relative scale %, clockwise degrees, opacity %]. First time 0, last 100. Picture, Overlay or B-roll only.')
    curve:Literal['Linear','Ease in','Ease out','Smooth']|None=None
    keys:list[list[float]]|None=Field(None,max_length=100)
    font:Literal['Segoe UI','Arial','Georgia','Impact','Consolas']|None=None
    colour:str|None=None
    anchor:Literal['Left','Centre','Right']|None=None
    marks:list[float]|None=None
    accent:str|None=None
    highlight:bool|None=None
    panel:bool|None=None
    narration:int|None=Field(None,ge=1)
    phrase:str|None=Field(None,min_length=1,max_length=160)
    occurrence:int|None=Field(None,ge=1)
    nudge:float|None=None
    follow:bool|None=None
    asset:str|None=None
    layer:int|None=Field(None,ge=1)
    at:float|None=Field(None,ge=0)
    duration:float|None=Field(None,gt=0)
    trim:float|None=Field(None,ge=0)
    motion:str|None=None
    gain:float|None=None
    fade_in:float|None=None
    fade_out:float|None=None
    duck:bool|None=None
    width:float|None=None
    x:float|None=None
    y:float|None=None
    border:Literal['Auto','On','Off']|None=None
    border_color:str|None=Field(None,pattern=r'^#[0-9a-fA-F]{6}$')
    thickness:float|None=Field(None,ge=.1,le=15)
    radius:float|None=Field(None,ge=0,le=50)
    framing:Literal["Fill 16:9","Original shape"]|None=None
    opacity:float|None=None
    start_x:float|None=None
    start_y:float|None=None
    travel:float|None=None
    click_at:float|None=None
    size:float|None=None
    height:float|None=None
    zoom:float|None=None
    dim:float|None=None
    tint:str|None=None
    label:str|None=None
    pointer:bool|None=None
    ripple:bool|None=None
    highlight:bool|None=None


@server.tool(annotations=ToolAnnotations(readOnlyHint=True,openWorldHint=False))
def choose_media()->dict:
    """Ask the user to pick files in ReelChisel. Returns session asset IDs, names, types and durations only. Photos default to five seconds. Do not request arbitrary paths."""
    return bridge.request('choose_media')

@server.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=True,openWorldHint=False))
def arrange_media(revision:str,items:list[Placement])->dict:
    """Propose up to 40 placements for one approval and undo. Use choose_media asset IDs. For Picture, B-roll or Overlay supply transforms and optional curve. Empty transforms remove existing layer motion. Scale and opacity multiply layer settings. Centres replace static positioning. Picture appends a video (trim, duration) or photo (duration, motion Still/Zoom in/Zoom out/Pan left/Pan right). Use edit_timeline for ordering and transitions. Other kinds use at in movie seconds (defaults to zero for new layers). B-roll places video over the main sequence without moving it. Use trim, duration, framing, width/x/y percentages, opacity and gain (default muted). Auto frames B-roll below 100 percent width in cyan. Set border On or Off, border_color #RRGGBB, thickness and radius as percentages of the shorter side. Image overlays stay above it. Overlay takes image, duration, width/x/y percentages and opacity 0–1. Music and Effects take audio, trim, duration, gain, fade_in/out seconds and duck during narration. Caption needs no asset. Supply text, at and duration in seconds, optional font, size, colour, accent, panel, highlight and centre x/y percentages. Preserve word count when correcting by layer number to keep timing. Otherwise provide marks (ordered start fractions in [0,1) per word) or expect evenly spaced highlights. Title needs no asset. Supply text, at and duration in seconds and keys as ordered [time percent, X percent, Y percent, scale percent, opacity percent] arrays from 0 through 100 time, e.g. [[0,50,50,90,0],[20,50,50,100,100],[100,50,50,100,100]]. Optional size at 1080p, font, colour #RRGGBB, anchor Left/Centre/Right and dark panel boolean. Tutorial needs no asset. For automatic timing use narration (one-based take), phrase, occurrence (one-based for repeats), nudge (signed seconds) and follow (default true) instead of at. The ripple lands on the first word. Inspect timed_words count first. If zero call narration_words to prepare timing. Explicit at detaches an existing link. Reinspect after edits. Set at and duration in seconds, target x/y and start_x/start_y in percent from top left, travel and click_at in seconds from cue start, width/height in percent, zoom 1–3, dim 0–80, size 40–250, tint #RRGGBB, pointer/ripple/highlight switches and label up to 36 characters. Supply layer number to adjust an existing layer in place. Inspect again before proposing scripts."""
    return bridge.request('arrange',revision=revision,items=[x.model_dump(exclude_none=True) for x in items])

@server.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False))
def narration_words(revision:str,narration:int,share:bool=False)->dict:
    """Prepare word timing for a one-based narration take. Missing times require approval for local offline analysis. If pending, wait then inspect_timeline for a fresh revision and retry. By default returns only a count. Request share=true only if you need the transcript and word offsets, which require separate approval. Use arrange_media Tutorial with narration and phrase to place a click."""
    return bridge.request('words',revision=revision,narration=narration,share=share)

@server.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False))
def propose_rough_cut(revision:str,mode:Literal['markers','sound','both']='markers',before:float=5,after:float=3,target:float=0,threshold:float=-38,pause:float=.8)->dict:
    """Open local review, never apply automatically. Markers uses source highlights. Sound removes quiet intervals from original audio. Both combines them. Before and after are seconds. Target is a maximum total in seconds (0 unlimited). Threshold is dB and pause is minimum silence in seconds. Wait for review before further edits."""
    return bridge.request('rough_cut',revision=revision,options=dict(mode=mode,before=before,after=after,target=target,threshold=threshold,pause=pause))

@server.tool(annotations=ToolAnnotations(readOnlyHint=True,openWorldHint=False))
def clip_transcript(revision:str,clip:int,share:bool=False)->dict:
    """Get availability of locally prepared source words for one timeline clip. Explicit share requests require a separate user approval. Use action look with a look object for cinematic effects. Use animate with transforms and optional curve for picture motion. Empty transforms remove animation. Key times are percentages. Trim and split times are source seconds."""
    return bridge.request('clip_transcript',revision=revision,clip=clip,share=share)

if __name__=='__main__':
    if '--http' in sys.argv:
        server.run(transport='streamable-http')
    else:
        # The SDK wraps and closes the stream buffers. Give it duplicates so
        # the Windows executable can still flush its original streams on exit.
        original=sys.stdin,sys.stdout
        try:
            sys.stdin=os.fdopen(os.dup(original[0].fileno()),'r',encoding='utf-8')
            sys.stdout=os.fdopen(os.dup(original[1].fileno()),'w',encoding='utf-8')
            server.run(transport='stdio')
        finally:
            sys.stdin,sys.stdout=original
