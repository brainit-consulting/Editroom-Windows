# Editroom for Windows backlog

## First candidate for 0.5.0 – In-app update notifications

**Status** Planned for consideration. No implementation or release date yet.

People who installed Editroom should be able to discover a newer version, review the changes and choose when to upgrade.

- Add **Help → Check for updates** and an optional background check with a non-blocking alert.
- Compare the installed numeric version with published GitHub Releases. Ignore drafts and make preview eligibility clear, including for people using the 0.4.0 preview.
- Show installed and available versions, release notes, **Get update**, **Remind me later** and **Skip this version**.
- Use the official Windows release installer and show verification information. Never interrupt editing, close an unsaved project or install without the user's choice.
- Keep offline editing available. Handle unavailable releases, network errors and incomplete downloads gracefully.
- Update the offline guide and test upgrade, dismissal, offline use and preservation of projects and settings.

**Rollout note** Version 0.4.0 has no update checker. Announce the first update-enabled installer through GitHub and the Editroom YouTube playlist so existing users know to upgrade manually.
