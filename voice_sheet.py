from pathlib import Path
import json
import sys
from personal_voice import prompts

target = Path(__file__).parent / "site/my-voice/prompts.js"
data = "const cues = " + json.dumps(list(prompts().items())[1:], indent=2) + ";\n"
if "--write" in sys.argv:
    target.write_text(data, encoding="utf8")
elif target.read_text(encoding="utf8") != data:
    raise SystemExit("Refresh website prompts with python voice_sheet.py --write")
