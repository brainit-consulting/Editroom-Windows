# Editroom for Windows backlog

## 0.5.0 – In-app update notifications

**Status** Manual and optional startup checks implemented. Keep the original goals below for reference. Verify the next live upgrade alert and consider installer verification inside the app. Versions through 0.4.1 need a manual upgrade.

People who installed Editroom should be able to discover a newer version, review the changes and choose when to upgrade.

- Add **Help → Check for updates** and an optional background check with a non-blocking alert.
- Compare the installed numeric version with published GitHub Releases. Ignore drafts and make preview eligibility clear, including for people using the 0.4.0 preview.
- Show installed and available versions, release notes, **Get update**, **Remind me later** and **Skip this version**.
- Use the official Windows release installer and show verification information. Never interrupt editing, close an unsaved project or install without the user's choice.
- Keep offline editing available. Handle unavailable releases, network errors and incomplete downloads gracefully.
- Update the offline guide and test upgrade, dismissal, offline use and preservation of projects and settings.

**Rollout note** Version 0.4.0 has no update checker. Announce the first update-enabled installer through GitHub and the Editroom YouTube playlist so existing users know to upgrade manually.

## Personal narration

0.20.0 covers local reference collection. Next test offline generation, pronunciation and blind comparisons on unfamiliar lines. Only approved voices should become selectable. Keep consent, deletion and agent permissions explicit.
See [My Voice](docs/my-voice-plan.md). Kokoro remains the default. Users can explicitly select an approved personal voice in Preferences.

## Personal Voice Studio microphone setup
Offer an optional spoken level check before recording. Measure peaks and room noise, suggest gain for −12 to −6 dBFS, warn about input clipping, and verify with a second reading. Offer automatic adjustment where supported with explicit consent for shared Windows changes and a restore option. Keep gain fixed during takes, retain manual controls and update help and screenshots.

## Personal Voice Studio transcription
Add Transcribe take using the existing offline Faster Whisper environment. Offer automatic drafts after recording as an opt-in. Show a reviewable draft tied to the original take, preserve existing words until accepted, and never mark a favourite automatically. Keep manual entry available without a model. Test switching takes during recognition, missing models, cancelled drafts and imperfect recognition of names, numbers and initials. Update the guide, reading companion and screenshots alongside the controls.
