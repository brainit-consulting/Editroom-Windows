# Windows roadmap

The current release is described in the [release history](CHANGELOG.md).

The [backlog](backlog.md) tracks follow-up testing for the optional update notifications introduced in 0.5.0. The 0.13 timeline supports shared zoom, snapping and independent layer cuts. Version 0.14 adds timed layer mixing, waveform alignment, mute, solo and lock. Version 0.15 adds editable titles with position, scale and opacity keyframes. Version 0.16 adds local transcription, editable captions and SRT exchange. Version 0.17 adds visual motion keys, easing and preview handles. Version 0.18 adds cinematic looks and reusable presets. Possible next steps include audio tools and broader Windows compatibility testing. These are proposals without promised dates. Suggest priorities in Discussions or file a concrete issue.

## Personal narration research

[My Voice design and model comparison](docs/my-voice-plan.md) · [Printable recording sheets](docs/voice-script.pdf) · [Editable script](docs/voice-script.md)

Personal voice generation is planned. Kokoro stays the starting default. Once a user approves a personal profile, the proposed Preferences setting lets them select it for future narration.

## Recording and personal voice milestones

[Recording recovery](docs/release-091.md) and [assisted rough cuts](docs/release-010.md) are available in preview. Continue testing long recordings and device sync. Improve review with transcript-based selections and clearer cut previews. 0.11.0 adds webcam overlays and independent mix levels. 0.12.0 adds optional editable recording projects. Next, test physical device sync and improve reliability and usability toward 1.0.0. Use 1.x for refinements and local voice experiments.

Target 2.0.0 for optional My Voice. Prototype offline reference-based speech first and compare with local fine-tuning before requiring training. Reuse the reading sheets above. Let speakers record, retry individual lines, compare unseen sentences and approve a profile before use. Keep samples local and deletable. Agents may draft scripts and request narration with an approved profile. Keep Kokoro available and selected by default until the user changes Preferences. Gate release on consent, model licensing, hardware tests and understandable pronunciation and intonation controls.
