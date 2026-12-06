"""Private local reference comparison. Run in an isolated qwen-tts environment."""
import argparse, os, time
from pathlib import Path

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('model',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--reference',nargs=2,action='append',required=True,metavar=('WAV','WORDS_FILE'))
    parser.add_argument('--sentence',required=True)
    parser.add_argument('--own-voice',action='store_true',required=True,help='I authorize synthetic previews of my own voice')
    args=parser.parse_args()
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',HF_HUB_DISABLE_TELEMETRY='1',DO_NOT_TRACK='1')
    # Keep experimental previews off the display GPU, including dependency probes.
    os.environ['CUDA_VISIBLE_DEVICES']=''
    os.environ['OMP_NUM_THREADS']='2'
    os.environ['MKL_NUM_THREADS']='2'
    import torch, soundfile as sf, numpy as np
    from qwen_tts import Qwen3TTSModel
    torch.set_num_threads(2)
    model=Qwen3TTSModel.from_pretrained(str(args.model.resolve(strict=True)),device_map='cpu',
        dtype=torch.float32,attn_implementation='sdpa',local_files_only=True)
    args.output.mkdir(parents=True,exist_ok=True)
    for i,(wav,words) in enumerate(args.reference,1):
        start=time.monotonic()
        audio,rate=sf.read(wav,dtype='float32',always_2d=True)
        reference=Path(words).read_text(encoding='utf-8-sig').strip()
        if not reference:raise ValueError('Missing reference text')
        torch.manual_seed(42)
        waves,sr=model.generate_voice_clone(text=args.sentence,language='English',
            ref_audio=(audio.mean(axis=1),rate),ref_text=reference,max_new_tokens=220)
        samples=np.asarray(waves[0]).reshape(-1)
        if not np.isfinite(samples).all() or np.max(np.abs(samples))<1e-5:raise ValueError('Invalid preview')
        samples=samples*(.85/np.max(np.abs(samples)))
        with (args.output/f'synthetic-preview-{i}.wav').open('xb') as out:
            sf.write(out,samples,sr,format='WAV',subtype='PCM_16')
        print(i,sr,len(samples)/sr,time.monotonic()-start,flush=True)

if __name__=='__main__':main()
