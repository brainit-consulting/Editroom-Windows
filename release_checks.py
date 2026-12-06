"""Check release consistency before pushing the Windows installer."""
import hashlib
import re
from pathlib import Path
from helpguide import VERSION, MEDIA, NAMES, PAGES, TIPS

base=Path(__file__).resolve().parent
assert re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+',VERSION)
assert VERSION in PAGES['About ReelChisel']
assert all(0<=index<len(NAMES) and hint for index,hint in TIPS.values())
assert all((MEDIA/name).is_file() for name in ('workspace.png','looks.png','motion.png','captions.png','titles.png','words.png','tutorial.png','broll.png','scripts.png','transitions.png','narration.txt','narration.png','personal-voice.txt','personal-voice.png','voice-script.md','map.png','cut.mp4','Evening.mp4','Morning.mp4'))
setup=base/'installers'/f'ReelChisel-Setup-{VERSION}.exe'
assert setup.name in (base/'README.md').read_text(encoding='utf-8')
digest=hashlib.file_digest(setup.open('rb'),'sha256').hexdigest()
assert Path(str(setup)+'.sha256').read_text().split()==[digest,setup.name]
print('Guide, version, download name and installer checksum agree:',VERSION)
