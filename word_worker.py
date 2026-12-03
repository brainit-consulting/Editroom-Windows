"""Optional offline recognizer, run in the user's local Faster Whisper environment."""
import json,os,sys
from pathlib import Path
os.environ['HF_HUB_OFFLINE']='1'
from faster_whisper import WhisperModel
model=WhisperModel('small.en',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
segments,_=model.transcribe(sys.argv[1],language='en',word_timestamps=True,condition_on_previous_text=False)
words=[[w.word.strip(),round(w.start,4)] for s in segments for w in (s.words or []) if w.word.strip()]
if not words:raise ValueError('No speech detected.')
Path(sys.argv[2]).write_text(json.dumps(words),encoding='utf8')
