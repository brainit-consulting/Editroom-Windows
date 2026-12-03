# B-roll delivery plan

Add moving cutaways above the main sequence. Keep the original dialogue, timing, transitions, voice and music. Default to a muted centred full-frame cutaway. Offer an inset, source trim, duration, placement, opacity and optional source sound. Keep titles above cutaways. Later B-roll entries cover earlier ones. Use absolute timeline seconds so the editor can reposition a cutaway independently.

Expose the same operation through My media, Tracks and reviewed MCP arrangements. Reuse timed bands, undo, relinking and recovery. Verify moving frames at the playhead and in exported video, start and end boundaries, unchanged underlying sound and total duration, optional sound, overlapping titles, saved projects and old formats. Update guide, practice material, version and installer together. Future options include clip anchoring, animated placement and independent transition handles.

## Implementation checkpoint

0.6.0 implements timed cutaways, original-shape and centre-cropped framing, optional source gain, shelf and Tracks controls, format 5 persistence and reviewed MCP placement. The synthetic render test checks motion, boundaries, title priority, inset framing and audio. The Windows UI exercise added a library clip, applied settings, displayed the inset, saved, undid, redid and reopened it. Clip anchoring and animated cutaway transitions remain future work.
