# Windows roadmap

The current preview is described in the [release history](CHANGELOG.md).

The [backlog](backlog.md) tracks follow-up testing for the optional update notifications introduced in 0.5.0. Other ideas include more timeline controls and broader Windows compatibility testing. These are proposals without promised dates. Suggest priorities in Discussions or file a concrete issue.

## Personal narration research

[My Voice design and model comparison](docs/my-voice-plan.md) · [Printable recording sheets](docs/voice-script.pdf) · [Editable script](docs/voice-script.md)

Personal voice generation is planned. Kokoro stays the starting default. Once a user approves a personal profile, the proposed Preferences setting lets them select it for future narration.

## Recording and personal voice milestones (planned)

Start with the [OBS gameplay exercise](docs/obs-gameplay.md). Target 0.9.0 for local game, window and display recording with preview, audio meters, shortcuts, markers, recoverable files and automatic library import. Keep OBS browsing. Require visible local consent to capture. Test interruptions, audio drift, focus changes and packaged playback before release. Lesson 8 will repeat the corner edit using the built-in recorder.

Target 2.0.0 for optional My Voice. Prototype offline reference-based speech first and compare with local fine-tuning before requiring training. Reuse the reading sheets above. Let speakers record, retry individual lines, compare unseen sentences and approve a profile before use. Keep samples local and deletable. Agents may draft scripts and request narration with an approved profile. Keep Kokoro available and selected by default until the user changes Preferences. Gate release on consent, model licensing, hardware tests and understandable pronunciation and intonation controls.
