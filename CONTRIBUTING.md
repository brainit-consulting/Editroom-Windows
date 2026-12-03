# Contributing to Editroom for Windows

Start with [Issues](https://github.com/brainit-consulting/Editroom-Windows/issues) for reproducible bugs and specific changes. Use [Discussions](https://github.com/brainit-consulting/Editroom-Windows/discussions) for questions and early ideas. Please keep Windows support here. Check existing reports before opening another.

## Make a change

1. Fork this repository, clone your fork and create a focused branch from main. Discuss larger changes first.
2. On Windows 11, install Python with Tk and FFmpeg with ffprobe and ffplay on PATH. In a virtual environment run `python -m pip install tkinterdnd2==0.7.0 -r requirements-agent.txt`, then `python desktop.py`.
3. Try the City Drive exercise in the README. Keep private recordings, local configuration and generated installers out of your change.
4. Update offline help, hints, practice instructions and affected screenshots alongside any user-facing change. See AGENTS.md.
5. Run relevant checks such as `python media_smoke.py`, `python help_smoke.py`, `python ui_smoke.py`, `python smoke.py`, `python narration_smoke.py`, `python scene_smoke.py`, `python test_agent_edits.py` and `python agent_smoke.py`. GUI checks need an interactive Windows desktop. Describe manual checks and anything untested.
6. Open a pull request against main. Include reproduction steps or before-and-after screenshots when useful. A maintainer reviews and manually merges accepted changes. Maintainers handle release versions and installers.

Respect the [code of conduct](CODE_OF_CONDUCT.md). Report sensitive problems privately using [SECURITY.md](SECURITY.md).
