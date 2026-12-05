import os
from pathlib import Path

def settings_root():
    base=Path(os.environ['LOCALAPPDATA'])
    legacy=base/'Editroom'
    return legacy if legacy.is_dir() else base/'ReelChisel'
