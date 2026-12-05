# ReelChisel for Windows

[Visit ReelChisel](https://reelchisel.brainit.site) · [Report a bug](https://github.com/brainit-consulting/reelchisel/issues)

ReelChisel is BrainIT’s independent Windows video editor. The current 0.18.1 installer, app and earlier lessons still display the former Windows project name, Editroom. Existing downloads and projects remain unchanged.


## 0.18.1

Guide screenshots now use their original resolution when space permits. Click an image or choose Enlarge screenshot for 100%, 200% or 300% zoom. Drag to pan and press Escape to close.

[Download Editroom Setup 0.18.1](https://github.com/brainit-consulting/reelchisel/releases/download/v0.18.1/Editroom-Setup-0.18.1.exe). This installer is unsigned. Windows may show an unknown publisher warning. Check the [SHA-256 checksum](installers/Editroom-Setup-0.18.1.exe.sha256) before running it.

**Editroom for Windows 11 · Stable release**

Drag video, images or audio into the outlined **Drop media here** area, or click it to browse. It stays visible above the library and lights up when files are ready to drop. Drag thumbnails onto the timeline to start editing. The refreshed dark toolbar highlights the main actions.

Choose **Looks** to style video, stills and unlocked B-roll. Try Golden hour, Cool night, Vintage print, Film noir, Wide cinema, Handheld or Action. Adjust temperature, contrast, saturation, vignette, film grain, shake and framing. Compare the result, save a reusable JSON preset or apply a look across the main sequence.

The offline guide includes illustrated practice steps. Connected agents can propose looks for review. Use **Play sequence** to check moving effects. Frame masks cover the edges inside the existing canvas. Separate titles and captions remain visible. Shake crops slightly. Reset look preserves ordinary Colour adjustments.

Save a copy before upgrading projects. Projects with looks require 0.18.0 or newer. Optional update checks default to stable releases on new installations. Existing preferences are retained.

Install FFmpeg with ffmpeg, ffprobe and ffplay on PATH. The Windows installer is unsigned. Compare its SHA-256 with the published checksum before running it. Hardware capture depends on your devices and FFmpeg build.

![Cinematic looks](guide/looks.png)

## Practice with City Drive

[Lesson 14 · Animate titles and sync captions to speech](https://youtu.be/tLW0AMskGig) · [Skool exercise](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=34a8ed3740774b698a3db0533ea61844)

[Lesson 15 · Expand a B-roll replay and add cinematic looks](https://youtu.be/odSf4cczmfU) · [Skool exercise](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=980760f4aff64ad49f08f3850f9f95cd)

[Download both exercises](https://github.com/brainit-consulting/reelchisel/releases/download/v0.18.0/City-Drive-14-15.zip). Extract the ZIP together. Open Start.json for lesson 14 or MotionStart.json for lesson 15. Compare your edits with Words.json and Finish.json.

## Earlier releases

## 0.17.0

Choose **Motion** to animate video, photos, B-roll and image overlays. Drag the centre, square or gold circle on the preview to position, resize or rotate. Adjust opacity, choose easing and copy motion between clips. Gold timeline diamonds mark the keys.

Try **Cinematic push-in** on the first practice clip. Sample the middle, drag the centre, save and choose **Play sequence**. The offline **Visual motion** guide includes a worked example and a connected-agent prompt. Agent proposals require review.

Motion uses relative clip time. Trimming stretches the animation to fit. Splitting keeps the cut pose and restarts easing on each side. A layer's existing width and opacity still apply. Check the rendered sequence for framing and transitions. Title animation stays in Titles.

Projects with visual motion require 0.17.0 or newer. Keep a separate copy for older editors. This Windows preview installer is unsigned. Verify its SHA-256 before installing.

![Visual motion controls](guide/motion.png)

## 0.16.0

Create editable captions in **Captions**. Type a line, import UTF-8 SRT, reuse timed narration or generate English captions from a recording. Choose individual sources or a batch. Review the text, adjust cue edges and fine-tune word starts. Place text on the picture and highlight each spoken word.

Recognition runs locally after a one-time Faster Whisper and small.en download. See **Help → Spoken word timing** for setup. No paid key is required. Optional connected agents can review project text and propose corrections and styling for approval.

Check spelling, line breaks and timing after picture edits. Untimed words use even spacing. Movie exports include visible captions. Export SRT separately for plain text and cue times. Projects with captions require 0.16.0 or later. Keep a separate copy for older editors.

This Windows preview installer is unsigned. Verify the SHA-256 before installation.

![Caption editor](guide/captions.png)

## 0.15.0

Create editable titles without preparing a separate image. Click the timeline ruler, choose **Titles**, type your text and apply a preset. Start with Opening zoom, Lower third, Still heading or Rolling credits.

* Click the preview to position text. Set its font, colour, size, alignment and optional dark background.
* Release the slider to sample a moment. Change position, scale or opacity and choose **Store key** before moving on. Motion between keys is linear.
* Save the title and use **Play sequence** to check the animation. Double-click the pink band to edit it. Resize to retime the keys or split to edit the pieces separately.
* Connected agents can propose titles through arrange_media. Inspect the text and timing before approving. Agent access remains opt-in.

Text does not wrap to the frame automatically. Add line breaks and check the first and last positions of long credits. Projects containing titles need 0.15.0 or newer. Keep a separate copy for earlier editors.

This is an unsigned Windows preview. Feedback, issues and pull requests are welcome.

![Editing a lower third over a practice clip](guide/titles.png)

## 0.14.0

[Watch Lesson 13](https://youtu.be/6VEXYb0DdDc) · [Free Skool exercise](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=8c9d0cdb576c49689161f602103a7f41)

Mix the City Drive soundtrack directly on the timeline.

* Click **Mute**, **Solo** or **Lock** on Music, Effects and B-roll bands. Right-click narrow bands for the same controls.
* Alt-drag vertically on Music or Effects to change gain. Shift-drag an edge inward to fade. Double-click for exact values.
* The waveform follows the time ruler. The gold line shows gain and fades. Enable ducking to lower music during scheduled narration takes.
* Solo affects sequence playback and export, including the main soundtrack and narration. Clear every Solo for the full mix. Mute takes precedence.
* Projects saved with active mute, solo or lock switches require 0.14.0 or later. Keep a separate copy for older editors.

[Download the City Drive practice project](https://github.com/brainit-consulting/reelchisel/releases/download/v0.14.0/City-Drive-Mix.zip). Extract the whole folder. Open Start.json and compare your work with Mix.json.

This is an unsigned Windows preview. Feedback, issues and pull requests are welcome.

![City Drive with the music waveform and mixer switches](docs/mixer-014.png)

## 0.13.0

[Watch Lesson 12](https://youtu.be/-oYBmyJZ-pw) · [Free Skool exercise](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=a92a88a1762849cf91d6d4f992d393e8) · [Last Turn practice files](https://github.com/brainit-consulting/reelchisel/releases/download/v0.12.0/Last-Turn.zip)

Zoom into a cut with **+**, pan with the scrollbar and choose **Fit** to see the whole movie. Click the seconds ruler to position the gold playhead.

* Right-click a B-roll, image, music or effects band to split it at the playhead. Duplicate a layer or remove it from the same menu.
* Drag the cyan edge to trim the beginning or the gold edge to trim the end. Hold Ctrl to bypass snapping. Escape cancels a drag.
* Click a band and use the arrow keys for 40 ms adjustments. Shift increases the step to half a second.
* Narration stays in Narration Studio. Tutorial pointers stay whole and manual timing releases their word link. Split audio outside its fades.

This is an unsigned Windows preview. Save a project copy before editing. Feedback, issues and pull requests are welcome.

![City Drive at four times zoom with the camera layer split menu open](docs/timeline-013.png)

## 0.12.0

[Watch Lesson 11](https://youtu.be/sLFrCT6PnFI) · [Free Skool exercise](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=9e3e0151a8e94c35aa8191fce556feb8)

In My media → Record, turn on **Also save Editable.json** before recording. Stop normally. Open the project shown in the recorder to edit the clean screen, camera and audio separately. Recording.mp4 remains ready to share.

* In Tracks, select Camera.mkv under B-roll to move, resize, hide, remove or frame it. Set opacity to zero to hide it.
* System.wav and Microphone.wav appear as independent Effects layers. Adjust volume and timing. Silent inputs with no samples are omitted.
* Keep the take folder intact. Each pause creates a new segment. Check layer timing after trimming. The editable mix and border can differ from the combined movie.
* Separate capture uses extra processing and storage and retains the full camera image. Recovery restores completed combined segments only. Test a short take on your hardware first.

Unsigned Windows 11 preview. Physical webcam latency and long-session drift still need device testing.

[Download the Last Turn practice ZIP](https://github.com/brainit-consulting/reelchisel/releases/download/v0.12.0/Last-Turn.zip)

## 0.11.0

[Watch Lesson 10](https://youtu.be/DFYvbKBJF8I) · [Free Skool exercise](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=87938a7ce4ad418a8ebadec0690d7643)

Record gameplay with a cyan-framed webcam inset. In **My media → Record…**, choose **Find cameras**, select a device and corner, then **Preview**. The inset is permanent in the combined MP4. Leave the camera off for clean footage. For commentary try **System % 25** and **Mic % 100** with both sources enabled. Listen to a short take first. Original WAVs remain in each numbered segment even when mixed at zero. Disable unwanted sources before recording.

[Release notes and limitations](docs/release-011.md) · [Video lessons](https://www.youtube.com/playlist?list=PLfGJv3BB7IOE)

## 0.10.0

[Watch Lesson 9](https://youtu.be/Qy0OSU76Ktg) · [Free Skool exercise](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=ead3ea018fe84c12bc31088a0deee655) · [Download the practice project](https://github.com/brainit-consulting/reelchisel/releases/download/v0.10.0/City-Drive-Rough-Cuts.zip)

Make a rough cut
Add recordings to your timeline. Choose Rough cut… under My media. Highlights keeps time around F8 markers and combines overlapping ranges. Remove quiet pauses analyses original audio, ignoring timeline volume. It keeps clips without audio and leaves a short margin at quiet boundaries. Highlights minus pauses combines both. Music and background noise can hide pauses. Quiet action can be worth keeping.

Choose seconds before and after each marker. Limit sets an approximate maximum duration before manual changes. Zero keeps all suggested time. Short limits can omit individual markers. Choose Suggest. Select a row and Play range to check the original footage. Double-click or use Keep / skip. Type source start and end seconds and choose Update times. Suggest again replaces your choices.

Save new project writes a separate straight-cut sequence. Open it from the folder button. Apply to timeline replaces the sequence with one undo step. Existing narration or layers require a separate project. Neither option carries across transitions, fades, narration or layers. Add those after reviewing your cuts.

For speech, select a source and choose Transcribe clip. This uses the same optional offline English Faster Whisper setup as spoken word timing. It analyses the original file locally. Only words inside the current trim are available for sharing. Save words writes a new text file with source seconds. Otherwise transcripts stay in memory until you close Editroom. Sharing words with an assistant requires approval.

Try asking your connected agent, “Use my highlights to suggest a 60-second rough cut. Keep five seconds before and three after each marker. Open the review and wait for me.” The propose_rough_cut tool opens review. inspect_timeline includes source highlights. clip_transcript reports availability and requests permission before sharing words. Reconnect your agent after upgrading to refresh its tool list.

## 0.9.1

After an interruption choose Record… → Recover… and select the take folder. Editroom rebuilds consecutive completed segments into a separate, checked copy in My media. Inspect later unfinished files manually. Audio inputs now share a timing origin and setup time is trimmed before mixing.

[Watch the built-in recording tutorial](https://youtu.be/aBCUlB_vTRU) · [Free Skool lesson 08](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=490cba30d34c41f29f453498b5c12908) · [Tutorial playlist](https://www.youtube.com/playlist?list=PLfGJv3BB7IOE)

Choose **Record…** under My media. Select an open game or window, or the first display. Preview the source and choose audio deliberately. Both audio switches start off. System audio includes other applications. Preview checks a still frame and updates during recording. Recording uses local FFmpeg at source size with software H.264 encoding.

Start with Record or F9 in the recorder. F9 pauses and resumes. F8 marks a highlight. F10 stops or cancels the countdown. Stop adds the MP4 to your library. Drag it onto the timeline to see cyan highlight triangles. Keep the take folder, including markers.json and the original segments. See Help for recovery and OBS alternatives.

## Earlier tutorials

[Record gameplay with OBS](https://youtu.be/yH5RQavGwnI) · [Free Skool lesson 07](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=6006b30ca8bb47d7afd3e7b156002839) · [Written exercise](docs/obs-gameplay.md)

[Watch the MCP word timing tutorial](https://youtu.be/8dnoQ5OHFlw) · [Follow free Skool lesson 06](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=5d5bd1e6469c4072b7ba0d1f4027bd4e) · [Download the City Drive exercise](https://github.com/brainit-consulting/reelchisel/releases/download/v0.8.0/City-Drive-Word-Sync.zip)

Extract the ZIP and open `Start.json`. The narrator says “car” twice, once beside the parked car and again on the road. Ask your connected assistant to place a pointer for each mention. Compare `Linked.json`, `Adjusted.json`, `Moved.json` and `Manual.json` to see what follows the narration after you edit it.

Tutorial pointers can follow a spoken word or phrase. New Kokoro takes include timestamps. For an older take or recording, optional local Faster Whisper analysis uses the cached English small.en model. No paid API key is needed.

Choose Tutorial, select the narration line and open Word timing. Select a word, choose its occurrence and adjust the click in 50 ms steps or type a signed offset. Save cue. Linked pointers follow the take and keep your adjustment. Dragging the timeline bar switches to manual timing. Linked projects need version 0.8 or later.

Try asking your connected agent “Place a pointer over the scissors when the second narration says split. Make the click 0.1 seconds early and keep it linked. Show me the proposal.” The agent can request local analysis with narration_words and propose placements with arrange_media. Sharing a full timed transcript needs separate approval. Project files retain analysed words.

![Choosing a spoken word and adjusting its timing](guide/words.png)

## 0.7.0

[Watch the City Drive pointer tutorial](https://youtu.be/YNtdbPQyCAE) · [Follow the free Skool lesson](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3?md=747ac0257a4e44929a5fc7159c37d7d8) · [Download the editable practice project](https://github.com/brainit-consulting/reelchisel/releases/download/v0.7.0/Practice-070.zip)

Extract the ZIP, open `Tutorial.json` and save a working copy. Double-click a Tutorial bar to see how the arrow reaches the scissors or highlights the car during the replay.

![Editroom pointer settings with the scissors highlighted](guide/tutorial.png)

Choose Tutorial to animate an arrow over a recording. Click the destination and Shift-click the starting point. Set a click ripple, spotlight, zoom or short label. Align the click to a narration line using a manual offset in seconds. Double-click the timeline bar to revise it. Render preview checks the timing.

Connected agents can propose pointers through arrange_media for approval. Try asking “At four seconds, move a pointer to the centre over 0.6 seconds, flash at five seconds and label it Split clip. Show me the proposal.”

Pointer projects use format 7. Save a separate copy for older versions. See Tutorial pointers in Help.

## 0.6.1

New B-roll insets get a rounded cyan border automatically below 100% width. In Tracks, choose Auto, On or Off, pick a colour and adjust weight and corner rounding. Apply changes to preview. Reset restores the cyan preset. Existing cutaways open unframed. Remove any separate frame graphic before enabling a built-in border on the same shot.

Newly saved B-roll projects use format 6 and require 0.6.1 or newer. Keep a separate copy for older editors.

Place moving B-roll above the main sequence while dialogue continues. Select a video in My media and choose Add B-roll at the playhead. In Tracks, trim the source, set duration, mix optional sound or reduce width for picture in picture. Image overlays remain above cutaways. Play sequence previews the mix. Connected agents can propose placements for review.

Save a separate project copy for older editors. Placement follows movie time when main clips move. The main sequence sets export length. Search Help for B-roll cutaways.

![Built-in cyan inset border](examples/screenshots/border.png)

[Watch the framed replay](https://youtu.be/MT7okWh1IuI) · [Free Editroom course for Skool members](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3)

[Try the 0.6.0 City Drive replay project](examples/city-060). It uses a separate transparent frame for compatibility.

An independent Windows implementation inspired by [Robbie Tilton's Editroom](https://github.com/robbietilton/Editroom), reviewed at b119f9d. The original MIT notice is preserved in LICENSE. This project is unaffiliated with the original developers.

[Install on Windows](#install-on-windows-11-x64) · [Try the practice edit](#try-the-city-drive) · [Browse screenshots](examples/screenshots)

![The media drop zone, preview, editing tools and timeline](guide/workspace.png)

*One recording, two eight-second clips and a voiceover for each scene. The practice exercise below walks you through this edit.*

## Join the project

Editroom is a work in progress. [Tell us what you tried](https://github.com/brainit-consulting/reelchisel/discussions), [report a Windows issue](https://github.com/brainit-consulting/reelchisel/issues/new/choose) or [send a pull request](CONTRIBUTING.md). Maintainers review and merge contributions manually.

[Roadmap](ROADMAP.md) · [Release history](CHANGELOG.md) · [Community guidelines](CODE_OF_CONDUCT.md)

## Install on Windows 11 x64

See the [current installer and checksum](#editroom-for-windows-11) above.

Recording requires the gfxcapture filter. Install FFmpeg with ffmpeg, ffprobe and ffplay on PATH first. Setup checks for all three. Python is included. Run Setup, then open Editroom from Start or the optional desktop shortcut. Remove it through Settings > Apps > Installed apps.

To reproduce the installer, build a fresh portable folder using the default dist output below, then compile setup.iss with Inno Setup 6. The installer appears under dist. Package only a clean build folder. Test the packaged editor, narration and agent adapter on Windows 11 with FFmpeg installed.

## Toolbar shortcuts

Hover over a control or reach it with Tab to read its name and action below the toolbar. Press F1 for the related guide. The scissors split a clip, the stacked pages duplicate it and the bin removes it from the timeline. The triangle plays one clip. Choose Play sequence to hear the complete mix.

## My media and OBS

Drop files from Explorer into the outlined area in My media or click it to browse. Library shortcuts persist locally across projects. OBS recordings reads the active standard Windows OBS profile and lists its recording folder newest first. Use Folder to override the location, Auto to reset and Refresh after recording. Portable OBS and nested recording folders may need manual selection.

Drag footage onto the timeline at the green insertion marker, double-click to append or use Add to timeline. Import video still appends directly. Timeline thumbnails identify the original source. The central monitor shows the selected frame. Only placed clips participate in export and agent editing. The library stays local and separate from project files. Removing a shortcut leaves the recording intact.

## Try the city drive

[Watch City Drive in Editroom 0.5.0](https://youtu.be/Dz5C-RCaseo) · [Editroom tutorials and development playlist](https://www.youtube.com/playlist?list=PLfGJv3BB7IOE)

Follow the [0.5.0 exercise](examples/city-050) with the transparent title, original music and exact mix settings. Compare the [original 0.4.0 walkthrough](https://youtu.be/KpTLTrivFHI) to see how the editor has changed. Both tutorials have English captions.

[Download the practice recording](https://raw.githubusercontent.com/brainit-consulting/reelchisel/main/examples/City-drive.mp4) and save it locally. This silent 30-second, 720p sample comes from Emile du Toit’s own Unity game. It is provided for learning and practising edits in Editroom. The software license does not cover the footage.

1. Drop the downloaded MP4 into My media and drag its thumbnail onto an empty timeline.
2. Enter 14 for In, 30 for Out and 22 for Split at source second. Choose Split.
3. Select the first clip. Open Transitions, choose Cross dissolve and apply it.
4. Open Scripts and write a short line for each eight-second clip. Try “The red car leaves the city streets” and “Ahead, the road opens up.” Choose Generate and fit.
5. Play sequence, save the project and export your own 16-second cut.

### Preview the transition

Select the first clip and open **Transitions**. Use **Preview this cut** to see how the 0.6-second cross dissolve looks before applying it.

![Transition dialog with Cross dissolve selected between clips one and two](examples/screenshots/transition.png)

### Narrate both scenes

Open **Scripts** to write each line or choose **Copy agent prompt** to ask your connected assistant for a draft. Review the text, select an available voice and choose **Generate and fit**. The example uses the optional local Kokoro voice.

![Scene scripts with separate start offsets, suggested word counts and narration for the two City Drive clips](examples/screenshots/scripts.png)

## Scene scripts and transitions

Open Scripts to write a line for each clip. For help drafting, choose Copy agent prompt, close the dialog and paste into your connected assistant. Review its proposed lines and select Generate and fit. Editroom measures local speech, tries a modest speed increase when needed and flags lines that need shortening. Linked speech follows its clip. Use Narration for individual takes, fixed timing and mix adjustments.

Select the outgoing clip and open Transitions. Preview a cut or apply a style across the sequence. Effects hold boundary frames to preserve the timeline length. Preview the sequence to hear narration too. Press F1 for the illustrated guide.

## Narration Studio

Choose a timeline position and open Narration. Generate a local voice or import a recording, listen, set timing and background level, then add the take to the purple track. Use Play sequence to hear the mix. Narration stays at absolute sequence times. Export stops at the video end.

Windows desktop voices use System.Speech. Optional offline Kokoro requires a trusted Python environment with English Kokoro dependencies, a cached hexgrad/Kokoro-82M model and English voice weights. Select that interpreter under Voice setup. No model weights are bundled. See the [narration guide](guide/narration.txt).

Narrated projects store scripts and audio paths in a versioned JSON object. Keep the recordings. Save a separate copy before opening newer projects in older versions. Recovery snapshots use the same format.

## Help inside the editor

Choose Help or press F1. Search the offline guide, enlarge the text, explore the numbered interface map and play the embedded split demonstration. Your first edit adds two silent practice clips to the current timeline. Right-click a main control for its topic. Drag the gold grip to scrub.

## Bring your own agent

[Watch MCP explained for beginners](https://youtu.be/w_12psn9j0E) · [Try the two practice prompts](examples/mcp-050)

Agents is off by default. Register the local adapter with Codex, Claude Desktop or Claude Code, restart the client and enable session access. Use your own eligible login. No model key is needed by Editroom. Source users and build environments must install dependencies with python -m pip install -r requirements-agent.txt. The installer bundles the adapter.

The inspect_timeline tool returns clip names and applied settings. The edit_timeline tool proposes a revision-checked batch for approval in the editor. Undo reverses the whole batch. The propose_narration tool opens an approved draft for local generation and placement. Inspection excludes saved scripts and audio paths. With separate approval, sample_frames shares reduced stills that your assistant may send to its provider. choose_media opens a local picker and arrange_media proposes placements for review. Export stays manual. While enabled, local processes can request timeline metadata. Your client may share that metadata with its provider.

ChatGPT users can sign into Codex. ChatGPT web needs a supported remote connection and appropriate workspace permissions. The optional loopback HTTP transport is for a separately configured private connector. Never expose it publicly. See [OpenAI connection guidance](https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt). Registration persists in client settings after uninstall. Remove the editroom entry there when no longer needed.

## Release maintenance

VERSION controls the title, guide, Windows executable metadata and installer version. Follow AGENTS.md for each release. Review guide content and visuals alongside changes. Run help_smoke.py, ui_smoke.py, smoke.py and agent_smoke.py in the build environment. Install PyInstaller before running build-portable.ps1.

## Run from source

Install Python 3.13 with Tk and an FFmpeg build including ffmpeg, ffprobe, ffplay and libx264. Put the executables on PATH. Download and extract this repository, install requirements-recording.txt into that Python environment, then double-click Launch Editroom.cmd.

1. Import one or more videos. Each row represents a clip in playback order.
2. Click the timeline to choose a source position. Play clip opens that clip in a separate player. Space pauses and Esc closes it.
3. Set source in/out times in seconds and volume (1 is original). Click Apply before changing selection. Split divides at the selected position. Use Up and Down to reorder. Ctrl+Z undoes recent sequence changes.
4. Save as JSON before closing. Projects reference original paths. Keep the media in place. Use Save as for a permanent named project.
5. Open Export settings to choose 720p, 1080p or UHD, frame rate and quality. Render preview creates a retained file under tmp* and opens the default player. Export MP4 needs a fresh filename. Keep the app open until rendering finishes. Default output is 30 fps H.264 with stereo AAC and letterboxing as needed.

## Scope and verification

One main sequence with timed B-roll, narration, music, effects and image overlays. Mac projects, integrated continuous timeline playback, native text titles, animated cutaway transitions and unrestricted automated editing remain future work. Use copies of important projects.

Run python broll_smoke.py for moving cutaways, timing and audio. Run python mixed_smoke.py for photo, overlay and audio checks. Run python smoke.py for synthetic audio and mute checks. Run python ui_smoke.py on a desktop for simulated Tk import, timeline selection, split, undo and 720p/UHD dimension checks. These checks do not assess subjective playback quality or long-form performance.

## Project safety

Ctrl+Y redoes an undone sequence change. Opening a project starts a fresh history. Opening or closing with unsaved sequence changes offers Save, Discard (No), or Cancel. Apply field edits first. Saves write a temporary file beside the destination before replacing it. Export settings remain session-only.

The automated desktop check also exercises redo, saving, cancelling an open, discarding edits and reopening the saved split sequence.

## Inspect a cut

Click or drag across the timeline to inspect the source frame at the split point inside the editor. Typing a valid source second also updates the monitor. Frame decoding runs in the background and skips superseded requests during dragging. The desktop test checks that a decoded frame reaches the Tk monitor. Continuous playback still opens separately.

## Clip colour

Apply any pending trim edits first. Select a clip and choose Colour to adjust brightness, contrast and saturation. Apply colour updates the monitor, playback and export. Reset colour removes the adjustment. Changes support undo and are saved with the project. The desktop test exercises the dialog and checks decoded monochrome output with a small colour conversion tolerance. LUTs and advanced grading remain future work.

## Delivery settings

Preview and export share session settings. Choose 24, 25, 30, 50 or 60 fps, or fractional rates 24000/1001, 30000/1001 and 60000/1001. High, Balanced and Compact use H.264 CRF 18, 23 and 28 respectively. File size varies with footage. The desktop test checks the settings menu and probes single-clip exports at 25, 30000/1001 and 60 fps. Long multi-clip timing remains unverified.

## Fade through black

Select a clip and choose Fades. Enter fade-in and fade-out durations in seconds. Zero disables that edge. For a transition through black, fade out the first clip and fade in the next. Audio follows the picture. If both fades exceed the available duration together, they shrink proportionally. Splitting copies the settings to both pieces.

Use Render preview or Export MP4 to see fades. The source monitor and single-clip player omit them. The desktop test saves a fade through the dialog. The media test measures brightness and sound at both ends and the middle of a rendered clip.

## Timing across cuts

The exporter rounds cumulative cut positions to the selected frame rate, keeping at least one frame per clip. It uses temporary MOV files with uncompressed stereo audio and encodes AAC once for the whole sequence. Allow extra temporary disk space for audio (about 11 MiB per minute) alongside video.

The media test joins twelve 117 ms edits at 30000/1001 fps. The measured result was 42 frames with both streams lasting 1.401 seconds. This checks short-sequence timing. Long recordings and subjective lip sync still need review.

## Play across cuts

Click a timeline position and choose Play sequence. The first play prepares a 720p copy with applied colour, volume and fades. FFplay opens separately at the selected position. Space pauses and Esc closes it. Seeking again reuses the copy during this session. Edits, source modification times and frame rate affect reuse. Temporary sequence files remain in tmp* folders beside the editor. Close playback before clearing them.

Playback uses the sequence snapshot from the button press. The editor cursor does not follow the player. The automated desktop test launches FFplay with dummy audio and video devices and checks a second seek into the next clip. Physical audio and visual sync remain unverified.

## Windows portable folder

The optional unsigned build includes Python and Tk. Install FFmpeg separately with ffmpeg, ffprobe and ffplay on PATH. Keep the entire Editroom folder together in a writable location and run Editroom.exe. Temporary media is stored alongside the executable.

To build on Windows, install the packages in requirements-recording.txt, PyInstaller and tkinterdnd2==0.7.0 in a Python environment with Tk. Run .\build-portable.ps1 in PowerShell. Use -Python to specify python.exe and -Output to select a fresh destination. The script checks packaged Tk initialization and a generated video import, export and duration probe. It does not install system components or publish binaries.

## Arrange clips on the timeline

Hold Shift and drag a clip onto its desired position. Release to move it. Ctrl+Z reverses the move. Up and Down remain available for short clips. Ordinary dragging scrubs the source. The gold marker and elapsed / total seconds show the selected edit position across the sequence. The desktop test simulates dragging a split clip, checks its new position and reverses the move.


## Recover applied edits

Each open sequence keeps a local JSON snapshot under %LOCALAPPDATA%\Editroom\Recovery. Applied changes, including removal and undo, replace the snapshot atomically. Opening a project starts another snapshot. Click Recover, sort by Date modified, open the desired file and use Save as to keep a named copy.

Snapshots remain after closing or discarding edits and contain source filenames and paths. Remove old snapshots manually when no longer needed. They exclude media, uncommitted field changes and export preferences. The desktop test checks separate snapshots and reopens one through Recover.

## Export safety

On Windows, the final MP4 appears only after encoding succeeds. If another file takes the chosen name during rendering, Editroom preserves it and reports the collision. Leave space beside the destination for the staged MP4. The editor waits for active renders before allowing normal window closure. Automated checks cover destination collisions and closing during sequence preparation.

## Reconnect moved media

Open a project or recovery snapshot. If a video is missing, select its new location once for all cuts using that path. Cancel leaves the current sequence open. Editroom checks that each cut fits and detects audio again. Verify that you selected the right footage, then use Save as to retain the repaired links. Relative paths are resolved from the project folder. The desktop test covers cancellation, shared source replacement and saving without changing the original project.

## Portable ZIP

The build also creates Editroom-Windows.zip and a SHA-256 checksum. It extracts the ZIP into archive-check and runs the packaged media check a second time before writing the checksum. Use Extract All and launch Editroom.exe from the extracted Editroom folder. Keep _internal beside it. FFmpeg is a separate prerequisite. This check uses the build machine and does not establish compatibility on a clean Windows installation.
