# ReelChisel 0.20.1

My Voice offers optional local English transcription using Faster Whisper, review before replacing words, level-adjusted copies and a readiness summary. Microphone settings remain manual. Personal speech synthesis is experimental and outside this installer.

# ReelChisel 0.20.0

Personal Voice Studio adds local guided microphone recording, WAV import, level checks, comparisons, transcripts and a favourite per prompt. Save a copy for narration. This release does not train a model. Kokoro is now the initial choice even before setup. Windows voices remain selectable.

# ReelChisel 0.19.0

New name, logo, Windows shortcuts, website and offline guide branding. Existing projects, settings and agent connections retain their storage paths.

# Editroom for Windows 0.18.1

Guide screenshots now use their original resolution when space permits. Click an image or choose Enlarge screenshot for 100%, 200% or 300% zoom. Drag to pan and press Escape to close.

# Editroom for Windows 0.18.0

**Editroom for Windows 11 · Stable release**

Drag video, images or audio into the outlined **Drop media here** area, or click it to browse. It stays visible above the library and lights up when files are ready to drop. Drag thumbnails onto the timeline to start editing. The refreshed dark toolbar highlights the main actions.

Choose **Looks** to style video, stills and unlocked B-roll. Try Golden hour, Cool night, Vintage print, Film noir, Wide cinema, Handheld or Action. Adjust temperature, contrast, saturation, vignette, film grain, shake and framing. Compare the result, save a reusable JSON preset or apply a look across the main sequence.

The offline guide includes illustrated practice steps. Connected agents can propose looks for review. Use **Play sequence** to check moving effects. Frame masks cover the edges inside the existing canvas. Separate titles and captions remain visible. Shake crops slightly. Reset look preserves ordinary Colour adjustments.

Save a copy before upgrading projects. Projects with looks require 0.18.0 or newer. Optional update checks default to stable releases on new installations. Existing preferences are retained.

Install FFmpeg with ffmpeg, ffprobe and ffplay on PATH. The Windows installer is unsigned. Compare its SHA-256 with the published checksum before running it. Hardware capture depends on your devices and FFmpeg build.

# Editroom for Windows 0.17.0

Choose **Motion** to animate video, photos, B-roll and image overlays. Drag the centre, square or gold circle on the preview to position, resize or rotate. Adjust opacity, choose easing and copy motion between clips. Gold timeline diamonds mark the keys.

Try **Cinematic push-in** on the first practice clip. Sample the middle, drag the centre, save and choose **Play sequence**. The offline **Visual motion** guide includes a worked example and a connected-agent prompt. Agent proposals require review.

Motion uses relative clip time. Trimming stretches the animation to fit. Splitting keeps the cut pose and restarts easing on each side. A layer's existing width and opacity still apply. Check the rendered sequence for framing and transitions. Title animation stays in Titles.

Projects with visual motion require 0.17.0 or newer. Keep a separate copy for older editors. This Windows preview installer is unsigned. Verify its SHA-256 before installing.

# Editroom for Windows 0.16.0

Create editable captions in **Captions**. Type a line, import UTF-8 SRT, reuse timed narration or generate English captions from a recording. Choose individual sources or a batch. Review the text, adjust cue edges and fine-tune word starts. Place text on the picture and highlight each spoken word.

Recognition runs locally after a one-time Faster Whisper and small.en download. See **Help → Spoken word timing** for setup. No paid key is required. Optional connected agents can review project text and propose corrections and styling for approval.

Check spelling, line breaks and timing after picture edits. Untimed words use even spacing. Movie exports include visible captions. Export SRT separately for plain text and cue times. Projects with captions require 0.16.0 or later. Keep a separate copy for older editors.

This Windows preview installer is unsigned. Verify the SHA-256 before installation.

# Editroom for Windows 0.15.0

Create editable titles without preparing a separate image. Click the timeline ruler, choose **Titles**, type your text and apply a preset. Start with Opening zoom, Lower third, Still heading or Rolling credits.

* Click the preview to position text. Set its font, colour, size, alignment and optional dark background.
* Release the slider to sample a moment. Change position, scale or opacity and choose **Store key** before moving on. Motion between keys is linear.
* Save the title and use **Play sequence** to check the animation. Double-click the pink band to edit it. Resize to retime the keys or split to edit the pieces separately.
* Connected agents can propose titles through arrange_media. Inspect the text and timing before approving. Agent access remains opt-in.

Keyframes currently apply to titles. Text does not wrap to the frame automatically. Add line breaks and check the first and last positions of long credits. Projects containing titles need 0.15.0 or newer. Keep a separate copy for earlier editors.

This is an unsigned Windows preview. Feedback, issues and pull requests are welcome.

# Editroom for Windows 0.14.0

Mix the City Drive soundtrack directly on the timeline.

* Click **Mute**, **Solo** or **Lock** on Music, Effects and B-roll bands. Right-click narrow bands for the same controls.
* Alt-drag vertically on Music or Effects to change gain. Shift-drag an edge inward to fade. Double-click for exact values.
* The waveform follows the time ruler. The gold line shows gain and fades. Enable ducking to lower music during scheduled narration takes.
* Solo affects sequence playback and export, including the main soundtrack and narration. Clear every Solo for the full mix. Mute takes precedence.
* Projects saved with active mute, solo or lock switches require 0.14.0 or later. Keep a separate copy for older editors.

[Download the City Drive practice project](https://github.com/brainit-consulting/Editroom-Windows/releases/download/v0.14.0/City-Drive-Mix.zip). Extract the whole folder. Open Start.json and compare your work with Mix.json.

This is an unsigned Windows preview. Feedback, issues and pull requests are welcome.

# Editroom for Windows 0.13.0

Zoom into a cut with **+**, pan with the scrollbar and choose **Fit** to see the whole movie. Click the seconds ruler to position the gold playhead.

* Right-click a B-roll, image, music or effects band to split it at the playhead. Duplicate a layer or remove it from the same menu.
* Drag the cyan edge to trim the beginning or the gold edge to trim the end. Hold Ctrl to bypass snapping. Escape cancels a drag.
* Click a band and use the arrow keys for 40 ms adjustments. Shift increases the step to half a second.
* Narration stays in Narration Studio. Tutorial pointers stay whole and manual timing releases their word link. Split audio outside its fades.

This is an unsigned Windows preview. Save a project copy before editing. Feedback, issues and pull requests are welcome.

# Editroom for Windows 0.12.0

In My media → Record, turn on **Also save Editable.json** before recording. Stop normally. Open the project shown in the recorder to edit the clean screen, camera and audio separately. Recording.mp4 remains ready to share.

* In Tracks, select Camera.mkv under B-roll to move, resize, hide, remove or frame it. Set opacity to zero to hide it.
* System.wav and Microphone.wav appear as independent Effects layers. Adjust volume and timing. Silent inputs with no samples are omitted.
* Keep the take folder intact. Each pause creates a new segment. Check layer timing after trimming. The editable mix and border can differ from the combined movie.
* Separate capture uses extra processing and storage and retains the full camera image. Recovery restores completed combined segments only. Test a short take on your hardware first.

Unsigned Windows 11 preview. Physical webcam latency and long-session drift still need device testing.

# Editroom for Windows 0.11.0

* Optional webcam inset with a cyan border, four corners and three sizes. Find cameras lists compatible DirectShow devices. Preview opens the selected camera briefly. Camera and audio start off.
* Independent system and microphone mix levels, with peak limiting. Original enabled WAVs remain available per segment. Meters show input. Windows default audio devices are used.
* Updated offline recording guide. Try a short take before a long session.

The inset is baked into the recording. Keep the camera connected and the game window at a fixed size. Physical camera compatibility, startup latency and long-session sync still need testing. Use OBS for separate video sources or more complex routing. This Windows 11 preview installer is unsigned.

# Windows release history

## 0.10.0

- Review marker-based and quiet-pause cuts, preview and adjust individual ranges, save a separate project or apply with Undo.
- Transcribe source clips locally with the optional English speech runtime. Share timed words only after approval.
- Added propose_rough_cut and clip_transcript to MCP.

## 0.9.1

- Recover completed segments to a separate verified copy. Preserve original media and highlight times.
- Align system and microphone clocks at startup, trim device setup time and save marker updates atomically.

## 0.9.0

- Record a game window or display locally with optional system and microphone sound.
- Preview the source, count down, pause, mark highlights and import the finished take.
- Keep capture segments for manual recovery. Cyan timeline markers stay out of exports.
- Added recording instructions to offline help and published the OBS gameplay lesson.

## 0.8.0

Tutorial pointers can follow a spoken word or phrase. New Kokoro takes include timestamps. For an older take or recording, optional local Faster Whisper analysis uses the cached English small.en model. No paid API key is needed.

Choose Tutorial, select the narration line and open Word timing. Select a word, choose its occurrence and adjust the click in 50 ms steps or type a signed offset. Save cue. Linked pointers follow the take and keep your adjustment. Dragging the timeline bar switches to manual timing. Linked projects need version 0.8 or later.

Try asking your connected agent “Place a pointer over the scissors when the second narration says split. Make the click 0.1 seconds early and keep it linked. Show me the proposal.” The agent can request local analysis with narration_words and propose placements with arrange_media. Sharing a full timed transcript needs separate approval. Project files retain analysed words.

## 0.7.0

Choose Tutorial to animate an arrow over a recording. Click the destination and Shift-click the starting point. Set a click ripple, spotlight, zoom or short label. Align the click to a narration line using a manual offset in seconds. Double-click the timeline bar to revise it. Render preview checks the timing.

Connected agents can propose pointers through arrange_media for approval. Try asking “At four seconds, move a pointer to the centre over 0.6 seconds, flash at five seconds and label it Split clip. Show me the proposal.”

Pointer projects use format 7. Save a separate copy for older versions. See Tutorial pointers in Help.

## 0.6.1

New B-roll insets get a rounded cyan border automatically below 100% width. In Tracks, choose Auto, On or Off, pick a colour and adjust weight and corner rounding. Apply changes to preview. Reset restores the cyan preset. Existing cutaways open unframed. Remove any separate frame graphic before enabling a built-in border on the same shot.

Newly saved B-roll projects use format 6 and require 0.6.1 or newer. Keep a separate copy for older editors.


## 0.6.0

Place moving B-roll above the main sequence while dialogue continues. Select a video in My media and choose Add B-roll at the playhead. In Tracks, trim the source, set duration, mix optional sound or reduce width for picture in picture. Image overlays remain above cutaways. Play sequence previews the mix. Connected agents can propose placements for review.

Save a separate project copy for older editors. Projects with B-roll use format 5. Placement follows movie time when main clips move. The main sequence sets export length. Search Help for B-roll cutaways.


## 0.5.0

Import stills and audio alongside footage. Use Tracks for photo motion, timed image overlays, music and effects. Pictures set export length. Search Help for Agent movie example to copy a promotional video prompt. Connected assistants can request files through your picker and propose arrangements. Review edits and generate narration locally. Help offers optional GitHub release checks and a link to upgrade manually.


## [0.4.1](https://github.com/brainit-consulting/Editroom-Windows/releases/tag/v0.4.1)

Compact action icons, mouse and keyboard hints, wrapping edit controls and a separate timeline clock. Short clips adapt their labels to the available width. Overlapping voiceovers share a visual span and remain individually editable.

## [0.4.0](https://github.com/brainit-consulting/Editroom-Windows/releases/tag/v0.4.0)

First tagged preview. Adds the media library, OBS folder discovery, drag insertion, a revised workspace and City Drive practice footage.

## 0.3.0

Added clip-linked narration, scene script proposals, transitions and raised buttons.

## 0.2.0

Added Narration Studio, timed voice mixing and agent narration drafts.

## 0.1.0

Initial versioned Windows preview with offline help.
