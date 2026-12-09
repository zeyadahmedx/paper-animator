---
name: add-voice
description: Synthesizes Kokoro-82M neural voiceover for projects/<project>/, auto-matches Manim timing, masters audio with FFmpeg, and exports synced MP4 and SRT captions. Use when the user invokes /add-voice or wants to add or change narrator voices.
---

# Add Voiceover

Synthesize Kokoro-82M narration for `projects/<project>/`, align scene durations automatically via `PaperScene`, master audio, and verify sync and pronunciation.

## Supported Presets

- `male` (default): professional, youthful American male (`am_michael:0.70,am_echo:0.30`, speed `0.95`)
- `male-energetic`: energetic younger American male (`am_puck`, speed `0.92`)
- `male-deep`: deeper documentary American male (`am_michael:0.65,am_fenrir:0.35`, speed `0.95`)
- `female`: warm American female (`af_heart:0.65,af_bella:0.35`, speed `0.95`)
- `british-male`: crisp British male (`bm_george`, speed `0.94`)
- `british-female`: warm British female (`bf_emma`, speed `0.95`)

## Workflow

1. Confirm `projects/<project>/narration_script.py` and `projects/<project>/animation.py` exist. Ask or infer the desired `--voice` preset (`male` if unspecified).
2. Run a fast draft voiced build first:
   - `./animator build <project> --draft --voice <preset>`
   - Wait for synthesis + `--draft` render + FFmpeg mastering to complete.
3. Verify pronunciation & visual-audio sync:
   - Listen to key WAV beats in `projects/<project>/audio/<preset>/` (or sample the first/technical beats) with your file reader tool to catch mispronunciations (acronyms, model names, awkward pauses) or clipped onsets.
   - Extract beat midpoint PNGs via `./animator frames <project> --voice <preset> --out /tmp/pa_voiced_<project>` and inspect frames to confirm visual timing still fits longer/shorter spoken beats.
   - If a phrase sounds unnatural, refine ONLY `tts_text` in `narration_script.py` (leave `caption` intact; use `[word](/ipa/)`, `[pause:0.4]`, an optional `PRONUNCIATIONS` dict, or per-beat dict `speed` when needed; avoid unnecessary em/en dashes), audition it directly with `./animator say "<text>" --play`, then re-run (`build.sh` uses SHA-256 caching so unchanged beats stay cached!).
4. Once draft QA passes, render high quality:
   - `./animator build <project> --hd --voice <preset>`
5. Report clickable links to `<project>_<preset>.mp4` and `<project>_<preset>.srt`.
