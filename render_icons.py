from action_icons import paths,tiles,folder
from pathlib import Path
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome')
 t=b.new_page(viewport=dict(width=120,height=120))
 for name in (paths|tiles).values():
  svg=(Path('dist/art/node_modules/lucide-static/icons')/(name+'.svg')).read_text(encoding='utf8')
  t.set_content('<style>body{margin:0}svg{width:120px;height:120px}</style>'+svg)
  t.screenshot(path=str(folder/(name+'.png')),omit_background=True)
 b.close()
