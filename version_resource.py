import re,sys
from pathlib import Path
v=Path(__file__).with_name('VERSION').read_text().strip()
if not re.fullmatch(r'\d+\.\d+\.\d+',v):raise ValueError('Expected major.minor.patch')
parts=tuple(map(int,v.split('.')))+(0,)
Path(sys.argv[1]).write_text(f"""VSVersionInfo(ffi=FixedFileInfo(filevers={parts},prodvers={parts},mask=63,flags=0,OS=262148,fileType=1,subtype=0,date=(0,0)),kids=[StringFileInfo([StringTable('040904B0',[StringStruct('ProductName','ReelChisel'),StringStruct('ProductVersion','{v}'),StringStruct('FileVersion','{v}')])]),VarFileInfo([VarStruct('Translation',[1033,1200])])])""")
