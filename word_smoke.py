"""Spoken timing, disclosure, approval, persistence and manual override checks."""
import json,os,tempfile,time
from pathlib import Path
from unittest.mock import patch
import editor as e,agents_ui as a,word_timing as wt,tutorial
from narration_smoke import children,press

def check():
    v=dict(at=1,words=[['Click',.1],['scissors.',.5],['CLICK',1.2],['scissors',1.6]])
    wt.identify([v])
    assert wt.matches(v,'click scissors')==[.1,1.2]
    try:wt.link(v,'scissors')
    except ValueError:pass
    else:raise AssertionError('Ambiguous phrase silently accepted')
    c=tutorial.make(0,click_at=1)
    wt.align(c,v,wt.link(v,'scissors',2,-.1))
    assert c['at']==1.5
    v.update(at=2,words=[['scissors',.1],['scissors',2.1]])
    assert not wt.sync([c],[v]) and c['at']==3
    assert wt.sync([c],[])
    c.pop('binding');assert not wt.sync([c],[]) and c['at']==3
    v.update(at=0);wt.align(c,v,wt.link(v,'scissors',1),fit=True)
    assert c['at']==0 and c['travel']==c['click_at']==.1

def exercise(root):
    errors=[];root.report_callback_exception=lambda *args:errors.append(args[1])
    root.update()
    src=e.helpguide.MEDIA/'Morning.mp4'
    wav=e.WORKSPACE/'voice.wav'
    e.run(['ffmpeg','-v','error','-f','lavfi','-i','anullsrc','-t','3',str(wav)])
    v=dict(path=str(wav),text='Click scissors scissors',voice='Legacy recording',at=0,duration=3,bed=1,gain=1,words=[['Click',.2],['scissors',1],['scissors',2]])
    project=e.WORKSPACE/'initial.json'
    project.write_text(json.dumps(dict(format=4,clips=[e.clip(str(src)),e.clip(str(src))],narration=[v],layers=[])))
    def load(path):
        with patch.object(e.mb,'askyesnocancel',return_value=False),patch.object(e.fd,'askopenfilename',return_value=str(path)):press(root,'Open project')
    def save(name):
        path=e.WORKSPACE/name
        with patch.object(e.fd,'asksaveasfilename',return_value=str(path)):press(root,'Save as')
        return json.loads(path.read_text())
    load(project);press(root,'Tutorial');w=root.grab_current();press(w,'Word timing')
    picker=root.grab_current()
    box=next(x for x in children(picker) if x.winfo_class()=='Listbox')
    box.selection_set(2);box.event_generate('<<ListboxSelect>>');root.update()
    fields=[x for x in children(picker) if x.winfo_class()=='TEntry']
    assert fields[1].get()=='2'
    fields[2].delete(0,'end');fields[2].insert(0,'-0.15')
    press(picker,'Align to word');press(w,'Save cue')
    data=save('linked.json');c=data['layers'][0]
    assert data['format']==8 and c['binding']['occurrence']==2 and abs(c['at']+c['click_at']-1.85)<1e-6
    load(e.WORKSPACE/'linked.json')
    press(root,'Narration');studio=root.grab_current()
    listing=next(x for x in children(studio) if x.winfo_class()=='Listbox')
    listing.selection_set(0);listing.event_generate('<<ListboxSelect>>');root.update()
    start=next(x for x in children(studio) if x.winfo_class()=='TEntry' and x.get()=='0')
    start.delete(0,'end');start.insert(0,'1')
    press(studio,'Update selected');press(studio,'Done')
    moved=save('moved.json')['layers'][0]
    assert abs(moved['at']+moved['click_at']-2.85)<1e-6
    assert moved['binding']['nudge']==-.15
    press(root,'Tracks');press(root.grab_current(),'Edit pointer')
    w=root.grab_current();press(w,'Manual timing');press(w,'Save cue')
    assert 'binding' not in save('manual.json')['layers'][0]
    agent=a.Agents(root,data['clips'],lambda:None,e.t.StringVar())
    agent.voices=data['narration'];agent.token='test'
    def call(action,**params):
        rev=a.describe(agent.rows,agent.voices,agent.layers)['revision']
        return agent.handle(action,dict(revision=rev,**params),time.time()+30)
    assert call('words',narration=1)==dict(timed_words=3)
    with patch.object(a.mb,'askyesno',return_value=False):assert call('words',narration=1,share=True)==dict(error='Declined')
    with patch.object(a.mb,'askyesno',return_value=True):assert call('words',narration=1,share=True)['words']==v['words']
    items=[dict(kind='Tutorial',narration=1,phrase='scissors',occurrence=2,nudge=-.15,x=60,y=70)]
    with patch.object(a,'approve',return_value=False):assert call('arrange',items=items)==dict(error='Declined') and not agent.layers
    with patch.object(a,'approve',return_value=True):
        call('arrange',items=items);assert agent.layers[0]['at']==c['at']
        call('arrange',items=[dict(kind='Tutorial',layer=1,at=.5)])
        assert 'binding' not in agent.layers[0]
    agent.token=None
    assert not errors,errors
    root.destroy()

if __name__=='__main__':
    check()
    with tempfile.TemporaryDirectory() as tmp:
        e.WORKSPACE=Path(tmp);os.environ['EDITROOM_MEDIA_HOME']=tmp
        with patch.object(e.t.Tk,'mainloop',exercise),patch.object(e.mb,'showerror',side_effect=AssertionError):e.main(e.WORKSPACE/'Recovery')
    print('Word timing, repeated phrases, disclosure, approval, reopen and manual override passed')
