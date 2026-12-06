"""Windows application entry point for the optional portable build."""
import shutil
import sys
from pathlib import Path
from tkinter import messagebox
import editor


def check():
    root = editor.t.Tk()
    root.withdraw()
    root.update()
    with editor.tempfile.TemporaryDirectory() as directory:
        src = str(Path(directory) / 'input.mp4')
        out = str(Path(directory) / 'output.mp4')
        editor.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc2=d=1', src])
        cue=editor.captions.make(0,1,'Caption check',highlight=True,marks=[0,.5])
        picture=editor.clip(src)
        picture['look']=dict(editor.looks.PRESETS['Action'],grain=12,temperature=15,vignette=18)
        picture.update(editor.mk.validate(editor.mk.presets(50,50)['Fade and turn'],'Smooth'))
        editor.render([picture], out, '1280:720',layers=[cue])
        if abs(editor.clip(out)['end'] - 1) > .05:
            raise RuntimeError('Unexpected export duration')
    root.destroy()


if __name__ == '__main__':
    try:
        missing = [name for name in ('ffmpeg', 'ffprobe', 'ffplay') if not shutil.which(name)]
        if missing:
            raise RuntimeError('Install FFmpeg and add its bin folder to PATH. Missing ' + ', '.join(missing))
        if '--check-words' in sys.argv:
            import word_smoke,word_timing
            word_smoke.check()
            if '--recording' in sys.argv:
                words=word_timing.recognize(sys.argv[sys.argv.index('--recording')+1])
                if not words:raise ValueError('No recognised words')
        elif '--check-broll' in sys.argv:
            import broll_smoke
            broll_smoke.check()
        elif '--check-media' in sys.argv:
            import media_smoke
            media_smoke.check()
        elif '--check-personal-voice' in sys.argv:
            import personal_voice_smoke
            personal_voice_smoke.check()
        elif '--check-narration' in sys.argv:
            import narration_smoke
            narration_smoke.check('--kokoro' in sys.argv)
        elif '--check-help' in sys.argv:
            import help_smoke
            help_smoke.check()
        elif '--check' in sys.argv:
            check()
        else:
            editor.main()
    except Exception as exc:
        if any(arg.startswith('--check') for arg in sys.argv):
            sys.exit(1)
        else:
            messagebox.showerror('ReelChisel could not start', str(exc))
        raise
