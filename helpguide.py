"""Offline help, contextual hints and an embedded animated demonstration."""
import subprocess, tempfile
import tkinter as tk
from tkinter import messagebox, ttk
from pathlib import Path

BASE = Path(__file__).resolve().parent
VERSION = (BASE / 'VERSION').read_text().strip()
MEDIA = BASE / 'guide'
PAGES = {
'Your first edit': """Make a short film in five minutes

1. Choose Add practice clips below. This appends two four-second animations to your timeline. Start with an empty editor if you want only the exercise. The samples are silent.

2. Select Evening. Enter 0.5 in In (s) and click Apply. You just trimmed half a second without changing the source.

3. Enter 2 in Split at source second. Click Split. The two pieces still play in order. Select the first piece and click Down to swap them. Try Undo and Redo.

4. Select Morning. Choose Fades, enter 0.5 for fade out and click Apply fades. Click near the left edge of the timeline and choose Play sequence to see the complete edit.

5. Choose Save as and name the project. Then choose Export settings, select 1280:720 and 30 fps, and click Done. Choose Export MP4 and enter a new filename. An exercise started in an empty editor lasts about 7.5 seconds.

Keep this guide open beside the editor. Select Editing the timeline to watch a cut being made.""",
'Find your way around': """Use the workspace picture below as a reference.

1. My media holds your library and OBS recordings. Project, agent and export controls are above the preview. The editing tools, including Looks, Motion and Captions, are on its right.
2. The monitor shows the source frame at the selected position.
3. Each row represents one piece of video. Select a row to edit it.
4. The timeline shows pieces in playback order. Wider pieces last longer. Thumbnails identify the source file. Use the monitor to inspect the actual cut.
5. The fields use seconds measured from the original file. Apply changes before selecting another piece.
6. The bottom buttons edit or play your selection. Hover or tab to a control to see its name and tip below the toolbar. Press F1 for help. Move away to see status messages again.

The folder opens a project and the disk saves a copy. Curved arrows undo and redo. The triangle plays one clip. Scissors split, stacked pages duplicate, the bin removes a timeline clip and arrows move it earlier or later. The time display above the timeline shows the playhead position and total duration. Narrow clips shorten or hide labels. Overlapping voiceovers share a purple span showing the count when space permits. Open Narration to edit individual takes.""",
'Importing media': """Bring footage into the sequence

Drag video, images or audio from Explorer into the outlined Drop media here area at the top of My media. It brightens and says Release to import. You can also click anywhere in the area or Tab to it and press Enter or Space to browse. If native dropping is unavailable, use the same area to browse. Importing here adds library items. Drag a thumbnail onto the separate timeline area to start editing. The local library remembers file paths across projects. Remove from library only forgets a shortcut. Select a thumbnail to see its full path. Filter by filename.

Make a rough cut
Add recordings to your timeline. Choose Rough cut… under My media. Highlights keeps time around F8 markers and combines overlapping ranges. Remove quiet pauses analyses original audio, ignoring timeline volume. It keeps clips without audio and leaves a short margin at quiet boundaries. Highlights minus pauses combines both. Music and background noise can hide pauses. Quiet action can be worth keeping.

Choose seconds before and after each marker. Limit sets an approximate maximum duration before manual changes. Zero keeps all suggested time. Short limits can omit individual markers. Choose Suggest. Select a row and Play range to check the original footage. Double-click or use Keep / skip. Type source start and end seconds and choose Update times. Suggest again replaces your choices.

Save new project writes a separate straight-cut sequence. Open it from the folder button. Apply to timeline replaces the sequence with one undo step. Existing narration or layers require a separate project. Neither option carries across transitions, fades, narration or layers. Add those after reviewing your cuts.

For speech, select a source and choose Transcribe clip. This uses the same optional offline English Faster Whisper setup as spoken word timing. It analyses the original file locally. Only words inside the current trim are available for sharing. Save words writes a new text file with source seconds. Otherwise transcripts stay in memory until you close ReelChisel. Sharing words with an assistant requires approval.

Try asking your connected agent, “Use my highlights to suggest a 60-second rough cut. Keep five seconds before and three after each marker. Open the review and wait for me.” The propose_rough_cut tool opens review. inspect_timeline includes source highlights. clip_transcript reports availability and requests permission before sharing words. Reconnect your agent after upgrading to refresh its tool list.

Record in ReelChisel
Choose Record… in My media. Open the game in a window first. Refresh, select its window and choose Preview for a still picture. The preview updates during recording. The display option includes other visible apps. Both audio sources start off. System audio includes notifications. Microphone uses the default input. Check the meters during a short test and play it back.

Webcam starts Off. Find cameras lists devices without filming. Select one, a corner and a maximum Width % (20, 25 or 33). Preview briefly opens the camera. Check the cyan inset clears the game map. The inset is fixed in Recording.mp4. For later changes, enable Also save Editable.json before recording. Choose Off for a clean screen recording. If unavailable, close other camera apps and check Windows camera access for desktop apps.

For separate tracks, select Also save Editable.json. This uses more disk and processing power and retains the full camera image and clean screen separately. Try 30 fps first. Stop normally, then choose Open project and select Editable.json in the take folder shown. My media and Add to timeline still use the finished MP4. Keep the whole folder together. In Tracks, edit Camera.mkv as B-roll to move, resize, restyle or remove it. Adjust System.wav and Microphone.wav independently under Effects. Pausing creates another set of tracks. Check timing after trimming the main footage. Choose Apply changes after each adjustment. Try Width 20, Horizontal 2 and Vertical 2 for a small upper-left inset. Opacity 0 hides it. Try System volume 0.35 and Microphone 1. Use Play sequence to hear the mix. Save your changes under a new name and export. The editable mix and border may differ slightly from the MP4. Recover rebuilds the combined movie only.

For commentary, enable both audio boxes, wear headphones and try System % 25 and Mic % 100. These percentages adjust the final mix with peak limiting. 100 is unchanged gain, 200 doubles amplitude. Meters show input before mixing. Even at zero, an enabled source saves its original WAV. Uncheck it to avoid capturing it. Record ten seconds, stop and listen before the full take. Change settings between takes.

Choose 30 or 60 frames per second and a quality level. Higher quality uses more disk space. Folder… remembers your destination. Record starts a three-second countdown. F10 cancels it. While the recorder is open, F9 starts with the recorder focused, then pauses or resumes. F8 saves a highlight time in seconds in markers.json alongside the recording. When you add Recording.mp4 to the timeline, cyan triangles show highlights inside the retained part of each clip. A highlight beyond the recorded frames is moved to the end of its segment when you pause or stop. Keep markers.json beside the MP4 for future imports. Markers do not appear in your export. F10 finishes. Use the buttons if another app owns a shortcut. Keep the source open and the same size throughout.

Stop adds Recording.mp4 to My media. Select Add to timeline before recording to insert it too. Each take has its own folder. Keep it with your project. Numbered folders retain original video.mkv and selected audio WAV files. After an interruption, open Record… → Recover… and choose the take folder. ReelChisel checks and joins consecutive completed part.mkv files starting at folder 1. It adds a new copy to My media and leaves originals intact. Recovery stops at the first missing part. Check later folders manually for playable video.mkv and separate WAV audio. An interrupted final segment may be incomplete.

To record a game in OBS Studio, create a scene and add Game Capture for the game window. Try Window Capture if the preview stays black. Check Settings → Output for the recording folder. Desktop audio can include other apps. Mute unwanted sources and play back a ten-second test. Stop recording before importing. Keep the original file when saving your project.

Choose OBS recordings to browse the active OBS profile, newest first. If detection fails, check the Videos fallback. Folder… remembers another location for ReelChisel. Auto resumes detection. Refresh after finishing a recording. Only files directly in the folder appear. Keep in library saves selected shortcuts.

Drag from either list to the lower timeline. The green line marks the nearest cut. Drop on the clip list to insert there, or double-click or choose Add to timeline to append. Explorer files can also go straight onto the timeline. Undo reverses a batch. Use Add B-roll for cutaway video. Use Tracks for photos, overlays, music and effects. Agents can inspect timeline metadata and request additional files through your picker. Use Scripts and Narration after arranging your footage.

For the original direct import shortcut, choose Import video and select one or more files. New clips appear at the end. Try MP4, MOV, MKV or WebM. Actual support depends on the codecs your FFmpeg installation can decode. For photos and audio use the outlined area in My media. Silent clips are supported.

Try the optional City drive practice video below. Save the silent 30-second MP4 from GitHub. Drag it into My media and onto an empty timeline. Set In to 14, Out to 30 and Split at source second to 22. Choose Split. Select the first clip, apply a cross dissolve in Transitions, then use Scripts to narrate both clips. Play sequence to check your edit.

Keep originals in a stable folder. Project files reference the media. Importing, trimming and removing clips leave the originals untouched.""",
'Editing the timeline': """Choose the part you want to keep

Select a row. In (s) is the first source second to keep and Out (s) is the ending boundary. For example, 3 and 8 keep five seconds. Click Apply before switching clips.

Drag the lime center grip or anywhere along the timeline to inspect frames. Click Split at an interior position to create two pieces. For a precise cut, type the source time first. To remove a middle section, split at both ends, select the middle and click Remove.

Hold Shift and drag a piece onto its new position, or use Up and Down. Duplicate repeats a piece. Undo reverses an applied change. Redo restores it.

The silent demonstration below shows the actual editor during a split. Watch the row count and timeline change.""",
'Playback': """Choose what to watch

Click the timeline to set the starting position. The lime marker shows the edit position and elapsed time. It stays put while the separate player runs.

Play clip starts one source piece with its colour and volume. Play sequence prepares a 720p copy including cuts and fades. The first run takes time. Later seeks reuse the copy until edits change. Space pauses in the player. Esc closes it.

Render preview uses your chosen export settings and opens the result in the default player. Wait for rendering to finish before closing ReelChisel.""",
'Colour adjustments': """Make one change at a time

Select a clip and choose Colour. Brightness lightens or darkens the image. Contrast increases or reduces separation between light and dark areas. Saturation controls colour intensity. Set it to zero for black and white.

Choose Apply colour and inspect the monitor. Reset colour removes the grade. Undo restores the previous change. The neutral values are 0 brightness, 1 contrast and 1 saturation.""",
'Volume and fades': """Balance sound and soften a cut

Volume is a multiplier. Enter 0 to mute, 0.5 for half amplitude or 1 for the original level. Click Apply. Values above 1 can distort loud passages.

Fades changes picture and sound together. Try a 0.5 second fade out on one piece and a 0.5 second fade in on the next for a transition through black. Zero disables a fade. Long fades shrink to fit. Splitting copies fades to both pieces.

Use Play sequence or Render preview to check fades. The source monitor and Play clip omit them.""",
'Exporting MP4': """Make a video you can share

Choose Export settings. Start with 1080p, 30 fps and High. Use 720p for smaller previews or UHD for detailed 4K sources. Match the source frame rate when possible. 30000/1001 means about 29.97 fps.

High retains more detail. Balanced and Compact usually produce smaller files. Click Done and choose Export MP4. Pick a fresh filename and keep the app open until the status line shows the result.

Output is widescreen H.264 with stereo AAC. Other shapes are padded to fit. Settings last for this session. Leave space for temporary video and audio plus the final file.""",
'Projects and recovery': """Keep an editable copy

Save as writes a JSON project. Open project restores your cuts and clears undo history. Export MP4 makes a playable movie. Keep both the project and its source files.

Recover opens local snapshots. Sort by Date modified, open the desired snapshot and use Save as. Snapshots contain paths and applied edits. Unapplied fields and media are excluded. Snapshots remain after closing or discarding changes in the local recovery folder.

If footage moved, locate the correct replacement when prompted. ReelChisel reconnects all cuts sharing that path. Check the result and save a new copy.""",
'Keyboard and mouse': """Quick reference

F1 opens help for the focused control. Right-click a main editor control for its topic. Hover for a short hint.

Ctrl+Z undoes a sequence change. Ctrl+Y redoes it.
Drag scrubs the timeline. Shift-drag reorders pieces.
Up and Down buttons move the selected piece.
Space pauses or resumes in the separate player. Esc closes it.

In this guide, search matches titles and instructions. A− and A+ change reading size. Clear restores the full list.""",
'Troubleshooting': """When something looks wrong

No picture? Select a clip and click inside its timeline segment. Check that the original still exists. Try an earlier frame near the end.

No sound? The practice clips are silent. Check the source, Volume and the Windows output device. Apply changes and restart playback.

Missing edits? Apply trim and volume changes before switching clips. Start Play sequence again after editing. Check fades in the sequence.

Export failed? Choose a new MP4 name in a writable folder. Check free space and source paths. Close playback before clearing old preview files.

Missing tools? Install FFmpeg with ffmpeg, ffprobe and ffplay on PATH, then reopen ReelChisel. The guide works offline.""",
 'Bring your own agent': """Connect your own assistant

Open Agents in the toolbar. Use your existing signed-in Codex, Claude Desktop or Claude Code account. ReelChisel does not charge for model calls or request API keys. Your provider’s plan, limits and permissions still apply.

1. Install the client. Codex and Claude Code registration require their command-line tools on PATH. For Claude Desktop, registration adds a reelchisel entry to its Windows configuration and backs up an existing file. Choose Register for your client and confirm. Restart the client and open a new conversation.

2. Import footage and apply any pending fields. Choose Enable session access. Only enable this on a trusted computer. Local programs can now request clip names, times, volume, colour and fade settings. Your assistant may send these details to its provider. Timeline inspection excludes media and full paths. The optional sample_frames tool sends reduced source pictures only after approval. Visible content may reach your provider.

3. Try asking “Use ReelChisel to inspect my timeline. Split the first clip at its midpoint and fade out the last clip over half a second.” The assistant can trim, split, move, duplicate, remove, adjust volume, grade, fade and propose transitions. With permission it can sample pictures and draft scene scripts. It cannot hear footage or export for you. Review the numbered proposal in ReelChisel within 90 seconds. Positions change after each operation. Decline or Apply edits. Undo reverses the whole batch.

Ask your agent to propose narration at a sequence time. Review the draft in Studio. Choose Generate and add, or generate and listen before placing it. Close Studio before the next tool call. Inspection includes timing and mix levels but excludes saved scripts.

4. Save your project yourself. Disable access when finished. Closing ReelChisel ends access. Registration stays in your client settings until removed there. Only one editor can own the connection.

ChatGPT subscribers can use Codex with an eligible ChatGPT login. ChatGPT web requires a supported remote connection. The optional HTTP button starts a local-only MCP endpoint at http://127.0.0.1:8765/mcp for a separately configured private connector such as OpenAI Secure MCP Tunnel. Check your workspace permissions. Never expose this unauthenticated endpoint publicly. No tunnel is installed automatically.

If tools are missing, restart the client, verify the registered executable and enable access. Close modal dialogs before requesting edits. Source users must install requirements-agent.txt in the same Python environment.""",
'Narration Studio': (MEDIA/'narration.txt').read_text(encoding='utf-8-sig'),
 'Scene scripts': """Write for one scene or the whole sequence

Import footage and split it at meaningful scene changes. Choose Scripts. Each row shows its time range and an approximate word budget. Type only where speech helps. Start (s) here is relative to the beginning of that clip. Set it to the moment the viewer should hear the line.

Pick one voice, speed and background level for the batch. Choose Generate and fit. ReelChisel measures the actual recordings, leaves a small ending margin and can try up to 12% faster speech. If a line still runs long, shorten it and retry. Successful takes are reused while the window remains open. Existing narration is protected. Clear conflicting lines before retrying. No partial batch is applied.

Afterward, open Narration to change one take, voice, timing or mix. Linked speech follows its clip when reordered. Fixed speech stays at its movie time. If a trim, split or removal leaves a linked take without space, resolve it in Narration before exporting. Undo reverses a whole batch.

Choose Copy agent prompt, close Scripts and paste into your connected assistant. With Agents enabled, you can also try asking “Inspect the timeline. Ask to see representative frames, write short lines that match the action and propose scene scripts. Leave the title silent.” Review each frame request before sharing. The agent sees only approved samples, so check names, context and timing. Review its draft and choose Generate and fit. Close the script window before requesting more tools.""",
'Transitions': """Choose how one shot leads into the next

Select the outgoing clip, then choose Transitions. Start with a short Cross dissolve to suggest time passing. Dip to black separates sections. Wipes and slides emphasize direction. Leave a Cut for fast dialogue.

Choose a duration. Preview this cut renders a short sample with source sound and no narration. Choose Apply transition to keep the effect. The optional every-cut box replaces all existing picture transitions in one undoable step. Choose Cut (instant) to remove an effect. The clip list names the outgoing effect. Choose Play sequence to review it.

Transitions hold boundary frames briefly and blend around the cut. They preserve the sequence length and original audio timing. Very short clips limit the effect duration. Existing clip fades still apply. Remove them in Fades if the image dims unexpectedly. Moving a clip moves its outgoing effect. A final clip has no visible outgoing transition.""",
'About ReelChisel': f"""ReelChisel for Windows {VERSION}

A Windows video editor by BrainIT Consulting. Visit https://reelchisel.brainit.site for downloads and tutorials.

This version edits one main sequence with B-roll, image overlays, narration, music and effects. Playback opens separately. Use Titles for animated text, Captions for subtitles, Motion for keyframes and Looks for cinematic effects. Each project has one main sequence."""
}
import tracks
PAGES['Photos, music and overlays']="""Drag files into My media and then onto the timeline. Photos start at five seconds. Drag the right edge or open Tracks for duration and motion. Apply transitions between pictures.

Select a transparent PNG and choose Add image overlay for a logo. Set placement and timing in Tracks. Audio drops start on Music. Use Tracks for effects, source trim, volume, fades and lowering music under narration. Drag a band to move it or double-click for precise settings.

Preview the sequence to hear the mix. Pictures determine export length. Trim longer music before setting its fade. Save a separate copy for older editors."""
PAGES['Agent movie example']=tracks.PROMPT+"""

Copy this prompt into your connected assistant. Enable session access in Agents. Ask it to use choose_media and select your pictures, footage and music in ReelChisel. Filenames, settings, scripts and approved sample frames may reach your assistant provider.

Review the arrangement and check duration after transitions. Review scene scripts, generate speech in Narration Studio and listen before exporting. Adjust music in Tracks."""
PAGES['Updates']="""Choose Check for updates above. Optional startup checks contact GitHub. New installations check stable releases by default. Enable Include early previews for prereleases. Existing saved preferences are kept. Save before running the installer from the release page."""
PAGES['B-roll cutaways'] = '''Show another video while the main story and its sound continue.

1. Add your main clip first. Import a second video into My media. Click the main timeline where the cutaway should begin. Select the second video in My media and choose Add B-roll. Dragging directly to the main timeline still inserts a regular clip. You can also choose Tracks → Add B-roll.

2. In Tracks, Timeline start is measured from the beginning of the movie. Trim skips seconds at the start of the source. Duration controls how long the cutaway stays visible. For example, set start 2, trim 1 and duration 3 to show source seconds 1–4 at movie seconds 2–5. Choose Apply changes, then Done.

3. Fill 16:9 crops around the centre. Original shape keeps the whole shot. Try width 35, horizontal 95 and vertical 5 for an upper-right inset. Opacity 1 is solid. Volume starts at 0 so dialogue continues uninterrupted. Raise it only if you want to mix in the second video's sound. Later cutaways cover earlier ones. Image overlays stay on top.

4. Border defaults to Auto on new B-roll. Reduce width below 100% for the rounded cyan frame. On always draws a frame. Off removes it. Choose Colour, set Weight % (0.1–15) and Corners % (0–50, zero for square). Both scale with the shorter side. Reset restores cyan, weight 2 and corners 9. Choose Apply changes. Older projects open with borders off. Separate PNG borders remain independent. Turn them off or remove them before enabling a built-in border.

5. Drag the purple B-roll band to move it, drag its gold right edge to resize or double-click for settings. Scroll the bands to see additional layers. Timing stays fixed when you rearrange main clips. Only the portion inside the movie plays. Use Play sequence for the full mix. Play clip shows just the source. Undo reverses a change.

6. Click the seconds ruler near your edit. Use + to zoom around the playhead up to 16×. Pan with the horizontal scrollbar beside Fit. The picture, voice and layer lanes share the same scale. Use − to step back or Fit to see the whole movie.

Practice a precise cut. Scrub halfway through a band. Follow the lime line down, right-click the band and choose Split at playhead. Move the second piece or double-click it to change its settings independently. Ctrl+Z restores the previous edit. Music and Effects keep their outer fades. Split outside a fade. Animated tutorial pointers stay whole.

7. Drag the cyan left edge to skip source material while keeping the end fixed. The gold right edge changes the end. Snap layers aligns nearby edges to cuts, other bands or the playhead. Hold Ctrl while dragging for free placement or press Esc to cancel. Click a band and tap Left or Right for 0.04 seconds, or hold Shift for half a second. Manual pointer timing releases its spoken word link. Right-click to duplicate after a layer or remove it. Extend the movie if a copy runs past the end.

Press F1 in Tracks for these steps. Try asking your connected agent to choose a video and propose a muted three-second B-roll inset at two seconds. Review the placement before applying. Newly saved B-roll projects require 0.6.1 or newer. Save a separate copy for older editors.'''
PAGES['Tutorial pointers']='''Show viewers where to click

Add your screen recording or a photo. Move the playhead near the instruction and choose Tutorial. Click the target in the picture. Shift-click where the arrow should start. Keep the label short, such as Split clip.

For a click at movie second 5, start at 4 seconds, travel for 0.6 seconds and set the click to 1 second into the cue. Leave time for the ripple. With narration, choose the line and enter the word offset you hear. Align click sets a fixed time. For automatic timing choose Word timing instead. Select a word or type a phrase, choose the occurrence and press Align to word. The click lands on the first word. Use the 50 ms buttons for small changes. Type −0.15 to lead speech by 150 milliseconds or +0.15 to follow it. Save cue and play the sequence to check by ear.

Follow keeps your adjustment when the take moves or is replaced using Update selected. If the word disappears, reconnect it or choose Manual timing. Dragging or resizing the bar, changing Movie start or changing Click after start switches to manual timing. Near the beginning ReelChisel shortens the approach to fit.

New Kokoro takes include timing automatically. For recordings, Windows voices and older projects choose Analyse audio locally. Save the cue and project to keep the estimated English transcript. See Spoken word timing for setup and an agent prompt.

Use the outline and dimming to isolate small buttons. Zoom above 1 magnifies the target. Keep zooms separate. Refresh placement after timing changes. Save cue, then double-click its timeline bar to revise it or remove it in Tracks. Render preview to check motion and speech together.

Pointers are visual annotations. They never operate the recorded app. Linked cues need 0.8 or later. Fixed pointers need 0.7 or later and an FFmpeg build with the ass filter.'''
PAGES['Spoken word timing']="""Start with Narration or Scripts. Generate a Kokoro take and place it. Choose Tutorial, click the visual target and select the narration line. Open Word timing, select a word, choose Align to word and save the cue. Double-click the bar to adjust it later.

Try this with a connected agent after closing dialogs.

“Inspect my timeline. Use narration_words if timing is missing. Propose a Tutorial pointer at X 50%, Y 93% when the first narration says scissors the second time. Lead the word by 0.10 seconds and keep it linked. Let me review the result.”

Replace the coordinates and phrase for your recording. The agent can request sample frames to help locate a button. Review the target and timing before approving. Inspect shares the count and existing cue settings, including linked phrases. Sharing a full timed transcript needs separate approval. Project files contain locally stored words. Treat them as you would the recording.

Optional English recording analysis

Install faster-whisper in a local Python environment with python -m pip install faster-whisper. While online, run python -c "from faster_whisper import WhisperModel; WhisperModel('small.en', device='cpu', compute_type='int8')" once in that environment to cache the model. In Narration → Voice setup select that Python executable, or leave blank for system Python. Analysis runs offline on CPU. No API key is required. Recognition can miss words or punctuation. Select the recognised wording, adjust by ear or use manual timing. Reanalyse after replacing audio outside ReelChisel.

Linked projects use format 8. Save a copy before editing older projects."""
PAGES['Narration Studio']+='''

Practice mixing speech over a drive

Keep the engine on the picture clip. Select the clip, set Volume to 0.70 and click Apply. In Narration, select an existing take. Leave Voice level at 1, set Original level during speech to 0.18 and choose Update selected. For a new take choose Add to track instead.

The engine now plays at 18 percent of its usual clip level during that take. Use 1 for no reduction. The dip follows the whole take, including silence inside it. Use separate takes with gaps to let the engine rise between sentences. No audio extraction is needed.

Choose Done and Render preview. Compare the same line at 1 and 0.18. For a single picture clip, try Fades with 1.2 seconds in and 2 seconds out. Apply fades affects the picture and its own sound. Finish the separate voice before the ending fade.'''
PAGES['Narration Studio']+='\n\nNew Kokoro takes include word times. See Spoken word timing to align tutorial pointers or analyse recordings.'
PAGES['Bring your own agent']+='\n\nUse narration_words and arrange_media to propose linked tutorial clicks. See Spoken word timing for permissions and an example.'
PAGES['Audio mixer and layer locks']='''Practice with a movie, narration and a music file. Use Play sequence to hear the mix. Play clip auditions the source.

1. Click Mute, Solo or Lock directly on a wide Music, Effects or B-roll band. A coloured button is on. For short bands, zoom in or right-click. You can also double-click the band, set the switches in Tracks and choose Apply changes. Mute silences its audio without hiding the picture. Solo isolates one or more bands and silences the main soundtrack and narration. Mute wins over Solo. Clear every Solo before exporting the full mix. The gold SOLO clock warns that the export will be isolated.

2. On Music or Effects, hold Alt and drag vertically for volume. Up raises it. The percentage is gain, with 100% at original level. The waveform shows source activity. The gold line indicates the level and fades. Hold Shift and drag inward from either edge for a fade. For exact seconds or to reset a fade to zero, double-click the band and apply the settings.

3. Right-click Music or Effects and enable Duck during narration. Music starts with this on. Set the background level for each take in Narration Studio. The sound dips for the scheduled take and comes back afterwards. Recorded microphone Effects do not trigger ducking. Solo silences narration and suspends ducking.

4. Lock layer protects that band from edits, including agent placement changes. Right-click again to unlock. Undo still works. Mute, Solo and Lock are saved with the project. Projects using these switches need 0.14.0 or newer. Save a separate copy for older versions.

Try a two-second fade at each end, lower music to 25%, then compare with ducking on and off. Listen through the full sequence before exporting.'''
PAGES['Photos, music and overlays']+='\n\nRight-click a sound band for mixing. See Audio mixer and layer locks for volume, fades and solo.'
PAGES['B-roll cutaways']+='\n\nRight-click a band for audio and locking options. See Audio mixer and layer locks.'
PAGES['Animated titles']='''Add a picture or video. Click the ruler where the title should start and choose Titles. Replace the sample text. Enter adds a new line. Choose an animation and click Apply preset to replace its keys, size, alignment and background.

Opening zoom fades in and grows. Lower third slides a name in near the bottom left. Still heading stays put. Rolling credits move upward. Give longer credits more seconds and adjust the first and last Y positions until every line clears the picture.

Try a lower third. Type a name and role on separate lines. Apply Lower third. Select a visible key, click the picture to position the text and choose Store key. Repeat for the other visible key to keep the name still. Choose Preview to check your changes. A zero-opacity or offscreen key is intentionally invisible.

Store changes before moving the slider. Release it to see the interpolated position at any moment. Time is a percentage of the title duration. To add a key, change Time to 50, choose Sample time to load the in-between values, set X, Y, Scale and Opacity, then choose Store key. Store each change before selecting another key. Motion between keys is linear. Keep the 0 and 100 endpoints. X and Y run from 0 at the left or top to 100 at the right or bottom. Values outside that range move text offscreen. Size uses a 1080p reference. Add line breaks if text extends outside the frame.

Save title stores your current edits too. Sampling alone adds no key. Double-click its pink band to edit. Drag to move, trim either edge to retime the animation or right-click to split, duplicate or remove. Gold diamonds mark interior keys. Titles appear above pictures and below tutorial pointers. Only time inside the movie exports. Scrub for individual frames and use Play sequence to check transitions and motion. Save the project to keep text editable. Title projects require 0.15.0 or later.'''
PAGES['Bring your own agent']+='\n\nConnected agents can read title text and animation settings. Try asking “Use arrange_media to propose a three-second Title saying Morning light. Fade in over the first 20 percent, hold and fade out. Show me the timing before I approve.” Review the edits, then double-click the pink band to refine them.'
PAGES['Captions']='''Practice with a video on the timeline. Open Captions, choose Add caption, type a short line and set its start and end in movie seconds. Click Preview. Click the picture to place the words. Try highlighting and sample different times. Apply the style to all cues if desired. Save captions, then save the project. Double-click a teal band to revise it.

For speech, choose a source and Generate. This appends cues. With several sources you can choose all picture clips with audio or all narration takes. A failed batch adds nothing. Try individual sources to isolate silent clips. See Spoken word timing for the one-time Faster Whisper installation and model download. No paid key is needed. Local English recognition uses the same optional offline model as spoken pointer timing. Timed narration can reuse its words. Check names and timing. Finish picture edits first because cues use movie time. Changing word count or importing plain text gives evenly spaced highlights. Resizing stretches word timing. Turn on Highlight current word. Edit word starts accepts one time per word in seconds from the cue start. For three words try 0 0.4 0.9 in a two-second cue. Clear the field to restore even spacing. Preview isolates the selected caption. Check simultaneous cues in Play sequence.

Import SRT appends UTF-8 subtitles. Export SRT saves text and cue times only. The movie includes visible styled captions. Check the rendered preview for overlaps and line breaks.

Optional connected agent prompt
Inspect my captions. Suggest spelling and punctuation fixes, preserve word counts and times, and propose white text with gold word highlighting. Let me review before applying.

A connected agent can read project text and may send it to its provider. Leave access off for local editing.'''
PAGES['Visual motion']='''Add the practice clips from Help. Select the first picture and choose Motion. Pick Cinematic push-in, apply the preset and sample the middle with the slider. Choose Smooth for a gentle start and finish. Save motion and use Play sequence to see the result. Gold diamonds mark keys.

Choose a picture, B-roll or image overlay in the target list. You can also right-click an unlocked visual band and choose Motion. Unlock locked B-roll before editing. The yellow circle rotates, the cyan square resizes and the plus moves. The outline follows your drag and the picture updates on release. Drag the centre to move, the corner to resize or the round handle to rotate. Dragging stores a key at the sampled time. For precise changes type values and choose Store key before sampling another time. Select a key to revise it. Changing Time and storing adds a new key. Delete the old interior key if you meant to move it. Keep the first and last keys. Time is a percentage of this clip. X and Y locate its centre in the movie. Positive angles turn clockwise. Scale and opacity multiply the underlying layer settings. Motion replaces static layer positioning. Inset to full frame compensates for the starting width and may crop the edges. For best detail start with full-width B-roll and Fill 16:9. Increase the base width if expansion exceeds 500%. Set its border to On if wanted. Use Still on photos to avoid combining two zooms.

Copy motion, then save. The copy lasts until you exit ReelChisel. Choose another target and paste. Timing adapts to the new length. Remove motion restores ordinary placement. Save the project separately. Use a new filename for compatibility with earlier versions. Check cuts after splitting because easing restarts on each side. Play sequence includes the effects. Source playback shows the original.

Agent example
Inspect my timeline. Propose a smooth push-in on picture 1 from 100 to 125 percent. Move the B-roll from a lower-right inset to the centre and fade it out at the end. Let me review the keys.'''
PAGES['Cinematic looks']='''Practice with the two clips from Help. Select a picture and choose Looks. Pick Golden hour, then adjust Temperature, Contrast or Saturation. Move the time slider to inspect another moment. Toggle Bypass selected look for comparison. Bypass only affects this preview.

Try Film noir or Vintage print. Vignette darkens the edges. Grain adds moving texture. Shake adds camera movement and crops slightly to hide the edges. Speed changes how rapidly it moves. Use Play sequence after applying to judge shake, grain and transitions. Individual preview grain samples may differ.

Frame mask adds black bars inside the existing canvas. Wide masks hide the top and bottom of a landscape frame. Square and 4:3 hide the sides. Check important details near the edges. Titles, captions and separate layers stay above the main picture mask. B-roll gets its own look before its border and motion. Right-click unlocked B-roll and choose Looks, or select it in the list.

Save preset writes a reusable JSON file. Load preset reads it on another clip or project. Reset look removes these effects and keeps ordinary Colour adjustments. Switching targets keeps individual drafts and clears the all-pictures checkbox. Also apply to every main picture replaces all main looks when you click Apply looks. Save the project separately. Projects using looks need 0.18.0 or newer.

Connected agent example
Inspect my timeline. Propose a warm look on the opening picture with gentle contrast and a 2.39:1 mask. Keep the captions readable. Show me the changes for approval.'''
PAGES['Personal Voice Studio']=(MEDIA/'personal-voice.txt').read_text(encoding='utf8')
NAMES=list(PAGES)
TIPS={
    'Looks':(NAMES.index('Cinematic looks'),'Style pictures and B-roll with colour, grain, camera shake and frame masks.'),
    'Motion':(NAMES.index('Visual motion'),'Move, resize, rotate and fade pictures, B-roll or overlays with keyframes.'),
    'Captions':(NAMES.index('Captions'),'Transcribe speech, edit timed text or exchange SRT subtitles.'),
    'Titles':(NAMES.index('Animated titles'),'Create editable headings, lower thirds and rolling credits with keyframes.'),
    'Tutorial':(NAMES.index('Tutorial pointers'),'Animate a pointer and align its click to a spoken word.'),
    'Add B-roll':(NAMES.index('B-roll cutaways'),'Show the selected video over the main picture at the playhead. Its sound starts muted.'),
    'Tracks':(NAMES.index('Photos, music and overlays'),'Adjust layers, volume, fades, mute, solo and locks.'),
    'Add image overlay':(NAMES.index('Photos, music and overlays'),'Place a picture over the sequence.'),
'Scripts':(13,'Write or review timed lines across clips.'),'Transitions':(14,'Choose an effect after this clip.'),'Narration':(12,'Generate speech or open My Voice to record, compare and save your own takes.'),'Agents':(11,'Connect your assistant and control session access.'),'Rough cut…':(2,'Review highlight and quiet-pause suggestions. Save a separate project or apply with Undo.'),'Record…':(2,'Capture a game window or display. Preview first and check audio. F10 stops.'),'Import media':(2,'Drop video, images or audio here, or click to browse. Then drag from My media to the timeline.'),'Import video':(2,'Append one or more videos.'),'Colour':(5,'Adjust brightness, contrast and saturation.'),
'Fades':(6,'Fade picture and sound together.'),'Recover':(8,'Find an automatic recovery snapshot.'),
'Open project':(8,'Open a saved JSON sequence.'),'Save as':(8,'Save applied edits as an editable project.'),
'Render preview':(4,'Render the full sequence using export settings.'),'Export MP4':(7,'Write a new playable movie.'),
'Export settings':(7,'Choose resolution, frame rate and quality.'),'Play clip':(4,'Play this piece from the selected source time.'),
'Play sequence':(4,'Play across cuts with fades from the selected position.'),
'Apply':(3,'Keep the entered trim and volume changes.'),'Split':(3,'Cut this piece at the selected source second.'),
'Duplicate':(3,'Repeat the selected piece.'),'Remove':(3,'Remove this piece from the edit.'),
'Up':(3,'Move earlier.'),'Down':(3,'Move later.'),'Undo':(9,'Reverse an edit (Ctrl+Z).'),
'Redo':(9,'Restore an undone edit (Ctrl+Y).'),'Help':(0,'Open the offline guide (F1).'),
'In (s)':(3,'First source second to keep.'),'Out (s)':(3,'Ending source boundary in seconds.'),
'Volume (1 = original)':(6,'Use 0 to mute or 1 for original volume. Click Apply.'),
'Split at source second':(3,'Enter a source time inside the clip, then click Split.'),
'Timeline':(3,'Click the seconds ruler or drag to scrub. Shift-drag to reorder. Right-click a band for editing and audio controls.'),'Clips':(1,'Select a piece to edit.')}

class Guide:
    def __init__(self,root,practice):
        self.root,self.practice=root,practice
        self.win=self.timer=self.tip=self.delay=None
        self.size=13
        root.bind('<F1>',lambda e:self.open(getattr(e.widget,'topic',0)))
        root.bind('<Control-F1>',lambda e:self.open(0))

    def hint(self,w,key):
        if key not in TIPS:return
        topic,description=TIPS[key]
        w.topic=topic
        bar,status=self.root.hint_bar
        def show(_):
            self.tip=w
            title=w.cget('text') if isinstance(w,tk.Button) and w.cget('text') else key
            bar.configure(textvariable='',text=f'{title}   ·   {description}   ·   F1 for help',fg='#ffdc83')
        def hide(_):
            if self.tip is w:self.hide()
        for event in ('<Enter>','<FocusIn>'):
            w.bind(event,show,add='+')
        for event in ('<Leave>','<FocusOut>','<ButtonPress>','<Escape>'):
            w.bind(event,hide,add='+')
        w.bind('<Button-3>',lambda _:self.open(topic),add='+')

    def hide(self):
        if self.tip is not None:
            bar,status=self.root.hint_bar
            if bar.winfo_exists():bar.configure(textvariable=status,fg='#86dfda')
        self.tip=None

    def stop(self):
        if self.timer:self.root.after_cancel(self.timer)
        self.timer=None

    def open(self,index=0):
        self.hide()
        if not self.win or not self.win.winfo_exists():self.build()
        self.query.set('')
        self.nav.selection_clear(0,'end')
        self.nav.selection_set(index)
        self.nav.see(index)
        self.read()
        self.win.lift()
        self.search.focus_set()

    def build(self):
        w=self.win=tk.Toplevel(self.root)
        w.title('ReelChisel '+VERSION+'   /   Offline help')
        w.geometry(f'{min(1060,w.winfo_screenwidth()-60)}x{min(740,w.winfo_screenheight()-100)}')
        w.configure(bg='#162633')
        w.bind('<Destroy>',lambda e:self.stop() if e.widget is w else None)
        w.bind('<Escape>',lambda _:w.destroy())
        header=tk.Frame(w,bg='#162633')
        if hasattr(self,'updates'):
            ttk.Button(header,text='Check for updates',command=self.updates.show).pack(side='right',padx=4)
        header.pack(fill='x',padx=14,pady=12)
        tk.Label(header,text='REELCHISEL   /   '+VERSION+'     •     Offline guide',bg='#162633',fg='#98e4d3',font=('Segoe UI',14,'bold')).pack(side='left')
        for label,delta in [('A+',1),('A−',-1)]:
            ttk.Button(header,text=label,width=5,command=lambda d=delta:self.zoom(d)).pack(side='right')
        side=tk.Frame(w,bg='#162633')
        side.pack(side='left',fill='y',padx=12,pady=10)
        tk.Label(side,text='Search the guide',bg='#162633',fg='white').pack(anchor='w')
        self.query=tk.StringVar()
        self.search=ttk.Entry(side,textvariable=self.query)
        self.search.pack(fill='x')
        ttk.Button(side,text='Clear',command=lambda:self.query.set('')).pack(fill='x',pady=5)
        self.nav=tk.Listbox(side,width=24,bg='#203748',fg='white',selectbackground='#147567',exportselection=False)
        self.nav.pack(fill='both',expand=True)
        self.nav.bind('<<ListboxSelect>>',lambda _:self.read())
        self.query.trace_add('write',lambda *_:self.filter())
        self.actions=tk.Frame(w,bg='#162633')
        self.actions.pack(side='bottom',fill='x')
        scroll=ttk.Scrollbar(w)
        scroll.pack(side='right',fill='y')
        self.body=tk.Text(w,wrap='word',bg='#fffdf6',fg='#162633',padx=20,pady=18,spacing2=4,spacing3=9,yscrollcommand=scroll.set)
        self.body.pack(fill='both',expand=True)
        scroll.configure(command=self.body.yview)
        self.zoom(0)

    def zoom(self,delta):
        self.size=max(11,min(23,self.size+delta))
        self.body.configure(font=('Segoe UI',self.size))
        self.body.tag_configure('title',font=('Segoe UI',self.size+6,'bold'),foreground='#116558')

    def filter(self):
        words=self.query.get().casefold().split()
        self.nav.delete(0,'end')
        for title,body in PAGES.items():
            if all(word in (title+' '+body).casefold() for word in words):self.nav.insert('end',title)
        if self.nav.size():self.nav.selection_set(0)
        self.read()

    def read(self):
        self.stop()
        for child in self.actions.winfo_children():child.destroy()
        self.frames=[]
        b=self.body
        b.configure(state='normal')
        b.delete('1.0','end')
        title=self.nav.get(self.nav.curselection()[0]) if self.nav.curselection() else ''
        b.insert('end',title or 'No matching topics','title')
        b.insert('end','\n'+PAGES.get(title,'Try a shorter word or choose Clear.')+'\n')
        if title==NAMES[0]:
            ttk.Button(self.actions,text='Add practice clips to timeline',command=self.practice).pack(pady=8)
        if title==NAMES[2]:
            import webbrowser
            ttk.Button(self.actions,text='Open City drive practice video on GitHub (9 MB)',command=lambda:webbrowser.open('https://raw.githubusercontent.com/brainit-consulting/reelchisel/main/examples/City-drive.mp4')).pack(pady=6)
        if title=='Agent movie example':
            def copy_prompt():
                b.clipboard_clear()
                b.clipboard_append(tracks.PROMPT)
                copy.configure(text='Prompt copied')
            copy=ttk.Button(self.actions,text='Copy example prompt',command=copy_prompt)
            copy.pack(pady=6)
        pictures={'Cinematic looks':'looks.png','Visual motion':'motion.png','Captions':'captions.png','Animated titles':'titles.png','Spoken word timing':'words.png','Tutorial pointers':'tutorial.png','B-roll cutaways':'broll.png','Narration Studio':'narration.png','Scene scripts':'scripts.png','Transitions':'transitions.png'}
        pictures[NAMES[1]]='workspace.png'
        pictures['Personal Voice Studio']='personal-voice.png'
        b.unbind('<Configure>')
        b.unbind('<Button-1>')
        if title in pictures:
            from PIL import Image, ImageTk
            with Image.open(MEDIA/pictures[title]) as source:
                original=source.convert('RGB')
            b.insert('end','Click the screenshot or choose Enlarge to inspect small controls. Scroll or drag to move around. Escape closes the viewer.\n')
            anchor=b.index('end-1c')
            width=0
            def fit(event=None):
                nonlocal width
                target=min(original.width,max(1,b.winfo_width()-48))
                if target==width:return
                width=target
                size=(width,max(1,round(original.height*width/original.width)))
                photo=ImageTk.PhotoImage(original if width==original.width else original.resize(size,Image.Resampling.LANCZOS),master=b)
                if self.frames:b.image_configure(self.image,image=photo)
                else:self.image=b.image_create('end',image=photo)
                self.frames=[photo]
            def enlarge():
                win=tk.Toplevel(b)
                win.title(title+' — screenshot')
                win.geometry('%dx%d'%(min(original.width+32,int(win.winfo_screenwidth()*.85)),min(original.height+86,int(win.winfo_screenheight()*.8))))
                bar=ttk.Frame(win)
                bar.pack(fill='x')
                area=ttk.Frame(win)
                area.pack(fill='both',expand=True)
                c=tk.Canvas(area,cursor='hand2',highlightthickness=0)
                for axis,side,fill in [('x','bottom','x'),('y','right','y')]:
                    scroll=ttk.Scrollbar(area,orient='horizontal' if axis=='x' else 'vertical',command=getattr(c,axis+'view'))
                    scroll.pack(side=side,fill=fill)
                    c.configure(**{axis+'scrollcommand':scroll.set})
                c.pack(fill='both',expand=True)
                item=c.create_image(0,0,anchor='nw')
                def zoom(n):
                    size=(original.width*n,original.height*n)
                    c.photo=ImageTk.PhotoImage(original if n==1 else original.resize(size,Image.Resampling.LANCZOS),master=c)
                    c.itemconfigure(item,image=c.photo)
                    c.configure(scrollregion=c.bbox(item))
                for n in (1,2,3):
                    ttk.Button(bar,text=str(n*100)+'%',command=lambda n=n:zoom(n)).pack(side='left')
                ttk.Button(bar,text='Close',command=win.destroy).pack(side='right')
                win.bind('<Escape>',lambda e:win.destroy())
                c.bind('<Button-1>',lambda e:c.scan_mark(e.x,e.y))
                c.bind('<B1-Motion>',lambda e:c.scan_dragto(e.x,e.y,gain=1))
                c.bind('<MouseWheel>',lambda e:c.yview_scroll(-int(e.delta/120),'units'))
                c.bind('<Shift-MouseWheel>',lambda e:c.xview_scroll(-int(e.delta/120),'units'))
                zoom(1)
                c.focus_set()
            fit()
            b.bind('<Configure>',fit)
            def inspect(event):
                box=b.bbox(anchor)
                if box and b.index(f'@{event.x},{event.y}')==anchor and box[0]<=event.x<box[0]+width:
                    enlarge()
                    return 'break'
            b.bind('<Button-1>',inspect)
            ttk.Button(self.actions,text='Enlarge screenshot',command=enlarge).pack(pady=5)
        if title==NAMES[3]:
            with tempfile.TemporaryDirectory() as folder:
                subprocess.run(['ffmpeg','-v','error','-i',str(MEDIA/'cut.mp4'),
                                '-frames:v','60',str(Path(folder)/'%03d.ppm')],
                               check=True,creationflags=subprocess.CREATE_NO_WINDOW)
                self.frames=[tk.PhotoImage(file=str(p)) for p in sorted(Path(folder).glob('*.ppm'))]
            self.image=b.image_create('end',image=self.frames[0])
            if len(self.frames)>1:
                self.frame=0
                self.toggle=ttk.Button(self.actions,text='Play split demonstration',command=self.animate)
                self.toggle.pack(pady=8)
        b.configure(state='disabled')
        b.yview_moveto(0)

    def animate(self):
        if self.timer:
            self.stop()
            self.toggle.configure(text='Resume demonstration')
            return
        self.toggle.configure(text='Pause demonstration')
        self.body.see('end')
        def advance():
            self.frame=(self.frame+1)%len(self.frames)
            self.body.image_configure(self.image,image=self.frames[self.frame])
            self.timer=self.root.after(167,advance)
        advance()


def modal_help(dialog):
    topic={'Clip colour':5,'Fade through black':6,'Preview and export settings':7}.get(dialog.title(),0)
    def explain(event=None):
        title=NAMES[topic]
        messagebox.showinfo(title,PAGES[title],parent=dialog)
    dialog.bind('<F1>',explain)
    tk.Button(dialog,text='Help (F1)',command=explain).pack(side='bottom')
