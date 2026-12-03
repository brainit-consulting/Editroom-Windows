"""Run in the separately configured local Kokoro Python environment."""
import json,os,site,sys
from pathlib import Path

job=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
if job.get('packages'):
    site.addsitedir(job['packages'])
os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1')
import torch,numpy as np,soundfile as sf
from kokoro import KPipeline
torch.set_num_threads(4)
voice=job['voice']
pipeline=KPipeline(lang_code=voice[0],repo_id='hexgrad/Kokoro-82M',device='cpu')
audio=[];words=[];samples=0
for part in pipeline(job['text'],voice=voice,speed=job['speed']):
    chunk=part.audio.numpy()
    for token in getattr(part,'tokens',None) or ():
        start=getattr(token,'start_ts',None)
        if start is not None and token.text.strip():
            words.append([token.text.strip(),round(samples/24000+max(0,float(start)),5)])
    audio.append(chunk);samples+=len(chunk)
Path(job['output']).with_suffix('.words.json').write_text(json.dumps(words),encoding='utf8')
if not audio:raise ValueError('No speech generated')
sf.write(job['output'],np.concatenate(audio),24000)
