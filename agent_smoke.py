"""Exercise the actual MCP transports and Tk review dialog with synthetic edits."""
import asyncio,os,sys,tempfile,threading,time,subprocess
from pathlib import Path
from unittest.mock import patch
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client
import editor as e
import agents_ui as a

cmd=sys.argv[1:] or [sys.executable,str(Path('agent_server.py').resolve())]
errors=[]
done=threading.Event()
async def test():
    async with stdio_client(StdioServerParameters(command=cmd[0],args=cmd[1:],env=dict(os.environ))) as streams:
        async with ClientSession(*streams) as client:
            await client.initialize()
            assert {t.name for t in (await client.list_tools()).tools}=={'inspect_timeline','edit_timeline','propose_narration','sample_frames','propose_scene_scripts','choose_media','arrange_media','narration_words','propose_rough_cut','clip_transcript'}
            async def call(name,**kw):
                result=await client.call_tool(name,kw)
                assert not result.isError,result
                return (result.structuredContent or e.json.loads(result.content[0].text))
            state=await call('inspect_timeline')
            assert len(state['clips'])==2 and 'path' not in state['clips'][0]
            assert 'status' in await call('clip_transcript',revision=state['revision'],clip=1)
            assert 'words' not in state['narration'][0]
            assert await call('narration_words',revision=state['revision'],narration=1)==dict(timed_words=2)
            review=await call('propose_rough_cut',revision=state['revision'],mode='sound')
            assert 'review opened' in review['status']
            assert await call('inspect_timeline')==state
            images=await client.call_tool('sample_frames',{'revision':state['revision'],'samples':[dict(clip=1,fraction=.5)]})
            assert not images.isError and images.content[0].type=='image',images
            batch=await call('propose_scene_scripts',revision=state['revision'],lines=[dict(clip=1,text='First light.')])
            assert 'review opened' in batch['status'],batch
            await asyncio.sleep(.5)
            motion=[[0,50,50,100,0,100],[100,50,50,120,5,90]]
            edits=[dict(action='look',clip=1,look=dict(temperature=20,aspect='2.39:1')),dict(action='animate',clip=1,transforms=motion,curve='Smooth'),dict(action='split',clip=1,at=2),dict(action='volume',clip=2,volume=.4)]
            changed=await call('edit_timeline',revision=state['revision'],edits=edits)
            assert changed['clips'][1]['look']['temperature']==20
            assert changed['clips'][0]['transforms'][-1][1:]==changed['clips'][1]['transforms'][0][1:]
            assert len(changed['clips'])==3 and changed['clips'][1]['volume']==.4,changed
            assert 'error' in await call('edit_timeline',revision=state['revision'],edits=edits)
            assert (await call('edit_timeline',revision=changed['revision'],edits=edits[-1:]))['error']=='Declined'
            draft=await call('propose_narration',revision=changed['revision'],text='Welcome aboard.',at=1.25)
            assert 'Draft opened' in draft['status']
            await asyncio.sleep(.6)
            with patch.object(a.fd,'askopenfilenames',return_value=[str(e.helpguide.MEDIA/'map.png'),str(e.helpguide.MEDIA/'Morning.mp4')]):
                picked=await call('choose_media')
            assert 'path' not in picked['media'][0]
            items=[dict(kind='Overlay',transforms=motion,curve='Ease out',asset=picked['media'][0]['asset']),
                   dict(kind='B-roll',look=dict(grain=12),asset=picked['media'][1]['asset'],at=1,trim=.5,duration=2,width=35,border='On',border_color='#28EDFF',radius=12),
                   dict(kind='Tutorial',narration=1,phrase='split',occurrence=2,nudge=-.1,x=65,y=40,label='Split clip',click_at=1),
                   dict(kind='Title',text='Opening',at=0,duration=2,keys=[[0,50,50,90,0],[100,50,50,110,100]]),
                   dict(kind="Caption",text="Good morn",at=0,duration=2,marks=[0,.3])]
            changed=await call('arrange_media',revision=picked['revision'],items=items)
            assert 'layers' in changed,changed
            assert changed['layers'][0]['transforms']==motion
            assert changed['layers'][0]['name']=='map.png',changed
            assert changed['layers'][2]['at']==.9 and changed['layers'][2]['binding']['nudge']==-.1
            assert changed['layers'][2]['label']=='Split clip' and changed['layers'][2]['click_at']==1
            assert changed['layers'][3]['text']=='Opening' and changed['layers'][3]['keys'][1][3]==110
            changed=await call('arrange_media',revision=changed['revision'],items=[dict(kind='Caption',layer=5,text='Good morning!',highlight=True)])
            cue=changed['layers'][4]
            assert cue['text']=='Good morning!' and cue['highlight'] and cue['marks']==[0,.3]
            assert changed['layers'][1]['look']==dict(grain=12)
            assert changed['layers'][1]['radius']==12
            assert changed['layers'][1]['kind']=='B-roll' and changed['layers'][1]['gain']==0
            assert 'error' in await call('arrange_media',revision=changed['revision'],items=items)
    process=subprocess.Popen(cmd+['--http'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        await asyncio.sleep(4)
        assert process.poll() is None
        async with streamable_http_client('http://127.0.0.1:8765/mcp') as streams:
            async with ClientSession(*streams[:2]) as client:
                await client.initialize()
                result=await client.call_tool('inspect_timeline',{})
                assert (result.structuredContent or e.json.loads(result.content[0].text))==changed
    finally:
        process.terminate()
        process.wait(timeout=10)

def worker():
    try:asyncio.run(test())
    except BaseException as exc:errors.append(exc)
    finally:done.set()

def exercise(root):
    root.update()
    root.report_callback_exception=lambda *args:errors.append(args[1])
    buttons=[w for f in root.winfo_children() for w in f.winfo_children() if isinstance(w,e.t.Button)]
    project=Path(d)/'spoken.json'
    wav=Path(d)/'test.wav'
    e.run(['ffmpeg','-v','error','-f','lavfi','-i','anullsrc','-t','3',str(wav)])
    voice=dict(path=str(wav),at=0,duration=3,bed=1,gain=1,words=[['Split',1],['split',2]])
    project.write_text(e.json.dumps(dict(format=4,clips=[e.clip(str(e.helpguide.MEDIA/f)) for f in ('Evening.mp4','Morning.mp4')],narration=[voice],layers=[])))
    with patch.object(e.fd,'askopenfilename',return_value=str(project)):
        next(w for w in buttons if w['text']=='Open project').invoke()
    next(w for w in buttons if w['text']=='Agents · Off').invoke()
    panel=next(w for w in root.winfo_children() if isinstance(w,e.t.Toplevel))
    next(w for w in panel.winfo_children() if isinstance(w,e.t.Button) and w['text']=='Enable session access').invoke()
    panel.destroy()
    drafts=[]
    answers=iter(['Apply edits','Decline','Apply edits','Apply edits','Decline'])
    def review():
        root.after(80,review)
        for w in root.winfo_children():
            if isinstance(w,e.t.Toplevel) and w.title()=='Rough cut · ReelChisel':
                w.tk.call(w.protocol('WM_DELETE_WINDOW'))
                continue
            if isinstance(w,e.t.Toplevel) and w.title()=='Scene scripts':
                w.destroy()
                continue
            if isinstance(w,e.t.Toplevel) and w.title()=='Narration Studio':
                script=next(x for x in w.winfo_children() if isinstance(x,e.t.Text))
                drafts.append(script.get('1.0','end-1c'))
                w.tk.call(w.protocol('WM_DELETE_WINDOW'))
                continue
            if isinstance(w,e.t.Toplevel) and w.title()=='Review agent edits':
                label=next(answers)
                next(b for b in w.winfo_children() if isinstance(b,e.t.Button) and b['text']==label).invoke()
    review()
    threading.Thread(target=worker,daemon=True).start()
    deadline=time.time()+75
    while not done.is_set() and time.time()<deadline:
        root.update()
        time.sleep(.01)
    if errors:raise errors[0]
    assert done.is_set() and drafts==['Welcome aboard.']
    for _ in range(3):next(w for w in buttons if w['text']=='Undo').invoke()
    assert next(w for w in root.winfo_children() if isinstance(w,e.t.Listbox)).size()==2
    root.destroy()
    print('MCP stdio and loopback HTTP, live editor, approval, rejection, revision and undo passed')

with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,EDITROOM_BRIDGE_DIR=d),patch.object(e.t.Tk,'mainloop',exercise):
    with patch.object(a.mb,'askyesno',return_value=True):e.main(Path(d))
