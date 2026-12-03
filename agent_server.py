"""Run as a local stdio MCP server, or explicitly select loopback HTTP."""
import os,sys
from typing import Literal
from pydantic import BaseModel,Field
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
import bridge

server=FastMCP('Editroom',host='127.0.0.1',port=8765,stateless_http=True,json_response=True)

class Edit(BaseModel):
    action:Literal['trim','split','move','duplicate','remove','volume','colour','fades']
    clip:int=Field(ge=1,description='One-based position after all previous operations')
    start:float|None=None
    end:float|None=None
    at:float|None=Field(None,description='Split at this source second')
    destination:int|None=None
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
    """Propose up to 40 sequential edits to the inspected revision. User must approve in Editroom. One undo reverses the batch. Times are source seconds. Trim shortens within existing bounds. Move uses a one-based destination."""
    return bridge.request('edit',revision=revision,edits=[e.model_dump(exclude_none=True) for e in edits])

@server.tool(annotations=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False))
def propose_narration(revision:str,text:str,at:float=0,speed:float=1,voice:str='')->dict:
    """Open an approved script draft in Narration Studio at a sequence second. The user chooses the local voice, generates, listens and places it. Close Studio before further tool calls."""
    if not 0<=at<=86400 or not .5<=speed<=2 or not 1<=len(text.strip())<=5000:
        raise ValueError('Check start, speed and script length')
    return bridge.request('narrate',revision=revision,text=text,at=at,speed=speed,voice=voice)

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
