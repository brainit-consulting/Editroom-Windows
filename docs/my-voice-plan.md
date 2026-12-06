# My Voice • design proposal, December 2026

The 0.20.0 recording stage is available under Narration → My Voice. It saves local reference takes and exact words. The synthesis, evaluation and agent features below are planned. Keep Kokoro installed and selected for new users. Preserve Windows voices, existing selections and rendered projects. If Kokoro is unavailable, explain setup and offer an explicit alternative. Never silently substitute a speaker.

## Recommended first experiment

Use a dedicated local speech model. Start with **Qwen3-TTS 12Hz 0.6B Base** in reference mode. Its paired audio and exact transcript can be reused across sentences. The Base checkpoint also has a documented path to real single-speaker fine-tuning later. This makes it the first candidate to test, not a measured winner. A general language model is optional for writing and coaching. No paid API key, hosted speech service or assistant subscription is required.

| Candidate | Reason to test | Constraint |
| --- | --- | --- |
| [Qwen Base weights](https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base), Apache 2.0 | Short references, reusable prompts, ten languages, future adaptation | Test Windows PyTorch without assuming FlashAttention. Base does not promise free-form emotion control. Compare 1.7B only if memory permits. |
| [Chatterbox Turbo](https://huggingface.co/ResembleAI/chatterbox-turbo), MIT | English comparison with expressive cues and a [publisher ONNX option](https://huggingface.co/ResembleAI/chatterbox-turbo-ONNX) | Verify dependency rights and actual PerTh marking in each runtime. Never assume the ONNX example enables it. |
| [Pocket TTS](https://huggingface.co/kyutai/pocket-tts), CC BY 4.0 weights | CPU candidate for laptops | Cloning weights require accepting access terms. Respect restrictions and attribution. Offer only by explicit opt-in. |

Recheck exact revisions, tokenizer, runtime, attribution and redistribution terms before distribution. Keep models optional, show size, source and terms before download, verify hashes, support offline import and removal. Avoid noncommercial-only weights in the general workflow. No hardware benchmark or voice-quality result is claimed.

## Record → compare → approve

1. Narration Studio offers **Set up My Voice** and an ordinary recording/import option. Require the speaker's informed permission, explain synthetic speech and sharing, and collect consent separately from reference material. Default to the user's own voice. No automatic harvesting from projects.
2. Choose microphone, import a clean recording or extract a selected OBS audio stream. Show device, input meter, headphones advice and a short playback check. Capture room tone separately. Keep original takes locally. Flag clipping, noise, long silence and overlapping speakers for review. Offer retake, trim, pause, resume and an editable verbatim transcript. Optional offline transcription needs its own download. Never guess accents or silently rewrite a reference.
3. Use the [recording sheet](voice-script.md). Quick start needs one clear short take and its exact words. Select a complete phrase appropriate for each engine. Compare multiple short references independently. Do not concatenate moods. Reference mode conditions generation without updating model weights. Show **Preparing a voice preview**, never a fictitious training percentage.
4. Play the real reference beside two loudness-matched generated readings of unseen text. Hide variant labels until voting. Score likeness, accent, rhythm, emphasis, clarity and natural endings separately. Include Neither, replay, headphones, new sentence and free notes. Test a real scene over background music. If identity drifts, retry a clean neutral reference. For flat delivery switch style take. For pronunciation edit spoken spelling. For rushed lines shorten or insert a deliberate pause. Preserve the previous best and change one variable per comparison.
5. Save named profiles with separate neutral, warm, energetic and reflective references. A/B each style, bookmark preferred takes, duplicate, rename, roll back and delete. Only the user can **Approve this version** locally. New experiments remain drafts. Approval never changes defaults.
6. **Settings → Preferences → Narration → Default voice** starts on Kokoro. Offer approved profiles and styles after setup, plus **Restore Kokoro**. Resolve explicit line choice, clip override, project voice, then personal preference. Show the resolved speaker before generation. Changes affect future takes only. If a profile is missing, retain audio and ask before rerendering.
7. Allow one line, selected scenes or the whole script. Keep written captions separate from spoken spelling, expand acronyms per project and offer sentence pauses, alternate takes and reference style per line. Expose only controls the engine supports. Keep manually locked takes. Audition before replacement. Fit by measuring real duration against the clip, allow gentle rate adjustment within user bounds, then offer shorter wording, more time or manual placement. Never truncate words. Preserve ducking, anchors, redo and export.

## Assistant and local paths

Every step works in-app with a guided script, manual feedback and deterministic coaching. Optional **Copy coaching prompt** works with any chat. A signed-in [Codex](https://developers.openai.com/codex/auth/) or [Claude Code](https://code.claude.com/docs/en/mcp) client, or registered Claude Desktop, can call local MCP tools subject to plan and permissions. The subscription stays in that client. Do not assume direct chat embedding, API credits, remote audio analysis or support for server-initiated sampling.

Propose session-scoped tools for opt-in summaries, suggesting new lines, requesting a local audition, proposing narration and reading user-selected feedback. Exchange opaque IDs, timing budgets and approved text only. Display exactly what may leave the PC. No raw voice, paths, embeddings or model files in MCP, logs, repositories or shared projects. Require local confirmation for each synthesis batch with exact script, profile, scope and destination. Agents cannot grant consent, approve a profile, change defaults, export a voice or bypass review. Recheck project revision and session expiry. Decline leaves everything unchanged.

Example coaching prompt

> Help me test my tutorial voice. Ask what sounded unlike me. Suggest two short lines that isolate that issue and one delivery change. Keep my accent. Wait for my listening notes before suggesting the next take. Do not request audio or approve anything for me.

## Engineering and release gates

Extend narration.generate with a provider interface and isolated, cancellable local worker. Reuse scene timing and review. Key cache by engine revision, profile revision, style, spoken text, rate, seed and processing. Store private originals and derived data under per-user restricted storage, separate from project recovery. Protect local keys with Windows user protection. Document backup scope, purge derivatives on deletion and explain that exported WAVs and external backups survive. Share projects as rendered audio with optional synthetic narration disclosure. Keep provenance and existing watermarks.

Benchmark identical unseen lines on Windows 11 with an 8 GB laptop GPU and 32 GB RAM, then CPU only. Test offline restart, cold load, warm latency, peak VRAM/RAM, cancellation, low disk, repeated paragraphs and simultaneous editor playback. Record failures, missing words, duplicates, accent drift and render seconds per audio second. Compare three takes per engine on short instructions, names, questions and a 90-second passage. Include real speech and Kokoro controls. Blind listening by the speaker decides suitability. Target a warm ten-second audition in under fifteen seconds on the reference GPU. Report actuals and offer slower background rendering on CPU.

Only investigate [real fine-tuning](https://github.com/QwenLM/Qwen3-TTS/tree/main/finetuning) if reference quality plateaus. Collect additional varied, accurately transcribed short clips in sessions, initially 10–20 clean minutes as an experiment. Reserve unseen text and a separate recording session for evaluation. Never train on generated feedback samples. Estimate storage and memory first. The published recipe is not proof of 8 GB Windows training support. Offer resumable local checkpoints only after feasibility testing. Compare against the approved reference baseline and roll back on regressions. No automatic cloud fallback.

Deliver in order: private benchmark, recording and comparison wizard, approved profiles and Preferences, scene integration, optional agent coaching, then conditional training. Before shipping test fresh installs, legacy projects, profile deletion, offline generation, consent denial, revoked agent access, undo and exported audio. Update in-app help, screenshots and installer with each shipped capability.

[Print the four recording sheets](voice-script.pdf).

## What “improve my voice” should do

| What the speaker hears | Next experiment | What to keep fixed |
| --- | --- | --- |
| Sounds like another person | Try a different clean reference, then compare engines | Same test line and playback level |
| Correct voice, wrong emphasis | Read the same idea with the intended stress. Save that reference as a style. If needed use the real recorded line. | Speaker profile and surrounding sentences |
| Mispronounces a name | Edit spoken spelling and save a project pronunciation entry | Caption spelling and reference |
| Rushes to fit | Shorten the line, split it at a natural pause or give it more time | Approved voice and pitch |
| Changes character halfway through | Reuse the approved reference, shorten generation chunks and regenerate the weak sentence | Neighbouring accepted audio |

For exact intonation, **Use my recording** should always be available beside synthetic takes. Preserve the original timing and let the editor trim silence. Do not promise word-level stress or transfer of a performance from a model that cannot provide it. Compare in context and let users accept individual sentences.

The recording sheets are a starter set. For an optional longer corpus, rotate through the user's own introductions, explanations, questions and endings. Show accepted clean minutes by style, suggest missing examples and stop requesting new takes when fresh listening tests stop improving. Let users edit every suggested line before reading. Track why each take was kept or rejected. Rejected takes stay out of model input. Keep evaluation sentences separate even when a project is duplicated.

### First benchmark record

Record one row per render with engine and exact revision, runtime, device, style, anonymous reference ID, test sentence ID, cold/warm time, generated duration, peak memory, failures and listener ratings. Randomize order. Repeat the best pair on another day. Never infer approval from a high score. If neither model sounds convincing, retain Kokoro and direct microphone imports and keep personal synthesis experimental.

See the [Qwen inference examples](https://github.com/QwenLM/Qwen3-TTS) for reusable prompts and the difference between Base cloning and separately trained preset voices. See [Claude local MCP setup](https://code.claude.com/docs/en/mcp) and [Codex MCP configuration](https://developers.openai.com/codex/mcp/) for client-side setup. Treat client features and license terms as version-dependent.

## Hardware-aware local model selection

Keep Kokoro as the initial narrator. My Voice offers Recommended and Choose manually. Detect the OS, architecture, usable acceleration backend, free device and system memory, disk space and requested language locally. A GPU name alone cannot establish compatibility. Only list tested runtime combinations as supported. ReelChisel ships on Windows today. Reserve macOS for a tested native build and benchmark Apple silicon independently.

Each provider owns an isolated runtime, pinned model revision, integrity manifest, licence, download and installed sizes, supported languages, memory requirements and removal instructions. Show these before opt-in download. Support offline installation. Never upload samples, silently install another engine or switch an approved voice after a hardware change.

Filter incompatible choices first. Offer a short local benchmark using a non-personal fixture and report cold start, seconds per second of speech, peak memory and failures. Test Qwen Base on compatible GPUs and evaluate a lightweight CPU candidate separately. Offer larger models only when measured headroom permits. Show why a candidate was recommended, allow manual selection and rerun after hardware changes.

Compare the same unseen sentence at matched listening levels. Separate technical compatibility from listener approval. Bind approval to model revision and reference identity. Require fresh review after changing either. Keep agent access off by default and limit approved agent requests to rendered narration, without exposing reference recordings.

Developer experiment: personal_preview.py accepts a local Qwen Base directory, a new output directory, repeated --reference WAV WORDS_FILE pairs, --sentence and explicit --own-voice consent. Run inside a separate qwen-tts environment. Keep references, words and rendered previews outside Git. The worker performs reference inference only. It does not train weights or approve a voice.
