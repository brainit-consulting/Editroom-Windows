# Editroom for Windows 0.9.0 · Recording preview

[Watch the built-in recording tutorial](https://youtu.be/aBCUlB_vTRU) · [Free Skool lesson 08](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=490cba30d34c41f29f453498b5c12908) · [All eight lessons](https://www.youtube.com/playlist?list=PLfGJv3BB7IOE)

Choose **Record…** in My media. Preview a game window or the first display, select audio deliberately and start a local take. F8 marks highlights, F9 pauses or resumes, and F10 stops. Cyan triangles appear when you add the recording to the timeline. OBS browsing remains available.

Install the unsigned Windows 11 preview below. Compare the installer with the SHA-256 file. Install FFmpeg with gfxcapture, libx264, ffprobe and ffplay on PATH. Python is included.

[Free Skool course](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3) · [OBS lesson](https://youtu.be/yH5RQavGwnI)

## Preview limitations

- Use a visible, unminimized window and keep its dimensions stable. Static or protected windows may stall or fail. Try OBS if needed.
- System sound includes other applications. Audio uses default devices. Check a short take before a long session. Physical microphone quality, long-session drift and different display configurations still need wider testing.
- Shortcuts are fixed while the recorder is open. Use buttons if another app owns them. Start locally in the recorder. MCP cannot initiate recording.
- Keep the take folder. Recovery is manual from retained segments. Interrupted segments may be incomplete. Highlights guide edits and do not render into the movie.

## Checks

Tested window capture, preview, cancellation, pause/resume, markers, import and a real City Drive replay. Two synthetic audio signals survived mixing and decoding. Editor, guide, layout, media, narration, MCP and packaging checks passed. Please report reproducible issues or propose changes through GitHub.
