# paper-animator

macOS-only workspace for turning paper artifacts (`context/<project>/`) into 3Blue1Brown-style Manim videos with optional Kokoro-82M voiceover (`projects/<project>/`).

## Directory layout

- `animator`: Root plug-and-play CLI (`init`, `doctor`, `new`, `demo`, `build`, `frames`, `list`, `voices`).
- `context/<project>/`: User-provided source files (LaTeX `.tex`, `.pdf`, figures, code). Read-only source inputs.
- `projects/<project>/`: Generated runnable video project containing `narration_script.py` and `animation.py`. Temp builds live under `projects/<project>/media/` and `projects/<project>/audio/` (gitignored).
- `engine/`: Shared Manim base scene (`PaperScene`), 3b1b visual primitives (`make_matrix_grid`, `make_arrow`, `make_bypass_arrow`, `make_chip`), and Kokoro TTS pipeline.
- `scripts/`: `setup.sh` (macOS environment bootstrap), `build.sh` (render, voiceover synthesis, FFmpeg audio mastering), `extract_frames.py` (draft frame sampling for QA).
- `.agents/skills/`: Agent skills (`/setup-env`, `/create-script`, `/generate-video`, `/add-voice`).

## Core rules

- **Platform**: Target macOS (`Darwin`) using `.venv/` and `.tinytex/` created by `./animator init` (which invokes `./scripts/setup.sh`). Keep `scripts/build.sh` overrides (`PAPER_ANIMATOR_VENV`, `PAPER_ANIMATOR_TINYTEX`, `PAPER_ANIMATOR_MODELS`) intact if using external installations.
- **Narration formatting**: Use colons, commas, parentheses, or periods for pauses (or `[pause:0.4]` in `tts_text` for explicit silence). `engine.pronunciation` automatically disambiguates letter `A` vs. article `a` (e.g., `Point A to Point B`), expands math/abbreviations (`4x4`, `10^-4`, `O(n^2)`, `vs.`), and applies built-in ML/math IPA overrides (`RoBERTa`, `Frobenius`, `LaTeX`, `arXiv`). For custom homographs or project-specific names, use inline IPA (`[read](/ɹˈɛd/)`), phonetic spelling in `tts_text`, or an optional `PRONUNCIATIONS = {...}` dict in `narration_script.py` while keeping exact spelling in `caption`. Audition tricky lines quickly with `./animator say "<text>"`.
- **Scene authoring**: Subclass `engine.scene.PaperScene` in `projects/<project>/animation.py` as `MainScene`. Wrap each beat with `with self.speak("<beat_id>"):` so the exact same code supports both `--silent` and `--voice <preset>` builds.
- **Visual hygiene**: Avoid overlapping labels/objects and frame-edge clipping. Keep generous buffers (`buff=0.3`+ where practical), use `engine.primitives.make_arrow` / `make_bypass_arrow` instead of default `Arrow` tips, and call `self.clear_all()` between scenes.
- **Verification**: Always run `./animator build <project> --draft` (or `./scripts/build.sh <project> -ql`) first, extract beat frames with `./animator frames <project>`, inspect frames visually with file reading, and inspect audio before running `--hd` (`-qh`).
