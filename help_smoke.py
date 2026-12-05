import tempfile
from pathlib import Path
from unittest.mock import patch
import editor as e
import helpguide as h

def exercise(root):
    errors=[]
    root.report_callback_exception=lambda *args:errors.append(args)
    root.update()
    assert h.VERSION in root.title()
    buttons=[w for f in root.winfo_children() for w in f.winfo_children() if isinstance(w,e.t.Button)]
    assert all(hasattr(w,'topic') for w in buttons)
    assert all(i<len(h.NAMES) and tip for i,tip in h.TIPS.values())
    help_button=next(w for w in buttons if w['text']=='Help')
    help_button.invoke()
    root.update()
    w=next(w for w in root.winfo_children() if isinstance(w,e.t.Toplevel))
    assert h.VERSION in w.title()
    def descendants(parent):
        for child in parent.winfo_children():
            yield child
            yield from descendants(child)
    nav=next(x for x in descendants(w) if isinstance(x,e.t.Listbox))
    body=next(x for x in descendants(w) if isinstance(x,e.t.Text))
    def click(label):
        next(x for x in descendants(w) if x.winfo_class()=='TButton' and x['text']==label).invoke()
        root.update()
    click('Add practice clips to timeline')
    assert next(x for x in root.winfo_children() if isinstance(x,e.t.Listbox)).size()==2
    old=body.cget('font')
    click('A+')
    assert body.cget('font')!=old
    for i,title in enumerate(h.NAMES):
        nav.selection_clear(0,'end')
        nav.selection_set(i)
        nav.event_generate('<<ListboxSelect>>')
        root.update()
        assert title in body.get('1.0','end')
        if title=='Agent movie example':
            assert any(x['text']=='Copy example prompt' for x in descendants(w) if x.winfo_class()=='TButton')
            assert h.tracks.PROMPT in body.get('1.0','end')
            with patch.object(body,'clipboard_clear') as clear,patch.object(body,'clipboard_append') as append:
                click('Copy example prompt')
                clear.assert_called_once()
                append.assert_called_once_with(h.tracks.PROMPT)
        if i in (1,3) or title in ("Cinematic looks","Visual motion","Captions","Narration Studio","Scene scripts","Transitions","B-roll cutaways"):assert body.image_names()
        if body.image_names() and i!=3:
            click('Enlarge screenshot')
            canvas=next(x for x in descendants(w) if x.winfo_class()=='Canvas' and hasattr(x,'photo'))
            original=canvas.photo.width()
            if title=='Cinematic looks':assert original==866
            for n in (2,3,1):
                click(str(n*100)+'%')
                assert canvas.photo.width()==original*n
            canvas.winfo_toplevel().destroy()
        if i==3:
            click('Play split demonstration')
            click('Pause demonstration')
    search=next(x for x in descendants(w) if x.winfo_class()=='TEntry')
    search.insert(0,'reconnects')
    assert nav.size()==1
    click('Clear')
    assert nav.size()==len(h.NAMES)
    w.withdraw()
    target=next(x for x in buttons if x['text']=='Colour')
    target.focus_force()
    root.update()
    target.event_generate('<F1>')
    root.update()
    assert 'Colour adjustments' in body.get('1.0','end')
    w.destroy()
    root.destroy()
    assert not errors,errors
    print('Guide topics, hints, practice, illustrations, animation, search, zoom and F1 passed')

def check():
    with tempfile.TemporaryDirectory() as d,patch.object(e.t.Tk,'mainloop',exercise):
        e.main(Path(d))

if __name__=='__main__':check()
