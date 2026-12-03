# Bring your own assistant to Editroom 0.5.0

[Watch MCP explained for beginners](https://youtu.be/w_12psn9j0E)

MCP stands for Model Context Protocol. Think of it as a bridge. You type in your assistant, the assistant asks Editroom about your project, and Editroom shows you proposed edits for review.

## Connect once

1. Install Editroom and its FFmpeg prerequisite using the [Windows setup instructions](../../README.md). Sign in to a supported assistant on your computer.
2. Click **Agents** in Editroom. Choose **Register with Claude Desktop**, **Register with Codex** or **Register with Claude Code**. Confirm the settings change. Codex and Claude Code need their matching command-line tools on PATH.
3. Fully quit and reopen your assistant. Start a new chat. Your provider’s plan, limits and tool permissions apply. Keep passwords and API keys out of Editroom.
4. For the desktop setup, leave optional HTTP off. ChatGPT in a browser needs separate connector setup. See **Agents → Connection guide**. Never expose the local endpoint publicly.

## Try it with a public clip

Open a fresh project and import the whole [30-second City Drive recording](../City-drive.mp4) once. Choose **Agents → Enable session access** and keep Editroom open. Local clients can now read timeline metadata. Your assistant may send names, settings and approved frames to its provider.

Paste this into your assistant. Allow the tool request if you are comfortable with it.

> Use Editroom to inspect my timeline. How many clips are there? Make no changes.

Expect one 30-second clip. If the assistant guesses or cannot find Editroom, check its tool list, restart it, start a fresh chat and verify that Agents is on. If the count differs, check your timeline before continuing.

> Use Editroom. Keep source seconds 14 to 22 and split at source second 18. Fade the last two seconds to black. Send all three edits for review together.

Return to Editroom promptly. Check the trim, split and fade values. Choose **Decline** to leave the timeline unchanged or **Apply edits** to make both four-second clips. Use **Play sequence** to see the fade. The practice recording is silent. **Undo** reverses the batch. Save a project copy or export an MP4 when ready.

Choose **Agents → Disable access and stop HTTP** when finished. Next session, enable access again.

The tutorial uses isolated Claude Desktop registration settings and a local MCP test client to demonstrate real tool requests. The prompt cards illustrate what to type. Your assistant’s wording and permission dialogs may differ.
