# Editroom 0.9.1 · Recording recovery

Open My media → Record… → Recover… and select the original take folder. Editroom joins consecutive completed segments, checks that the result decodes and imports a separate copy. The original recording stays intact. If a segment is missing, inspect later folders manually. An interrupted final segment may be incomplete.

System sound and microphone now share a timing origin. Device setup time is trimmed before mixing. Marker updates are written atomically.

The recovery test rebuilt two segments with a deliberately invalid old manifest, preserved highlight timing and verified that the original MP4 was unchanged. Synthetic two-source mixing passed. Physical-device drift over long recordings still needs wider testing.

[Free course](https://www.skool.com/codedungeon-1002/classroom/ca80e4b3) · [Recording walkthrough](https://youtu.be/aBCUlB_vTRU)

Unsigned Windows 11 preview. Install FFmpeg with gfxcapture, libx264, ffprobe and ffplay on PATH.
