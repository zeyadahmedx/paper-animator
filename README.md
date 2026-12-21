# paper-animator

[![Latest Release](https://img.shields.io/github/v/release/zeyadahmedx/paper-animator)](https://github.com/zeyadahmedx/paper-animator/releases/latest)

Turn academic papers, LaTeX, figures, and code into **3Blue1Brown-style Manim videos** with optional **Kokoro-82M voiceover** on macOS.

<p align="center">
  <img src="assets/attention-demo.gif" alt="Scaled Dot-Product Attention animation rendered by paper-animator" width="800" />
</p>

> [!WARNING]
> **Beta Disclaimer:** `paper-animator` is currently a **beta version** under active development and was orchestrated by **Gemini 4 Neon**. Features, CLI flags, and generated scripts/animations may change, and outputs should be reviewed for technical and visual accuracy.

## Quick Start

Requires **macOS** with Python 3.10+ and [Homebrew](https://brew.sh) (used by `./animator init` to install `pkg-config`, `cairo`, `pango`, and `ffmpeg` if missing).

```bash
# 1. One-time setup (.venv, Manim, Kokoro-82M weights, TinyTeX)
./animator init

# 2. Render and open the bundled example
./animator demo --open

# Or render the 4-beat Scaled Dot-Product Attention demo shown above
./animator build attention-demo --medium --open
```

## Make a Video From Your Paper

1. **Create a project folder:**
   ```bash
   ./animator new my-paper
   ```
2. **Drop in your sources:** place `.pdf`, `.tex`, figures, or code inside `context/my-paper/`.
3. **Ask your AI coding agent:** *"Create a narrated video for `my-paper`"* — or step through manually with `/create-script`, `/generate-video`, and `/add-voice`.
4. **Validate before rendering:**
   ```bash
   ./animator validate my-paper
   ./animator build my-paper --draft --voice male --open
   ```
5. **Inspect frames, then render HD:**
   ```bash
   ./animator frames my-paper --voice male --open
   ./animator build my-paper --hd --voice male --open
   ```

> [!NOTE]
> Agent skills live in `.agents/skills/` and load automatically in supported coding agents, so plain-English requests work out of the box.

## Included Demos

| Project | Beats | Highlights |
| :--- | :---: | :--- |
| `example-demo` | 2 | Minimal low-rank matrix geometry template (`./animator demo`) |
| `attention-demo` | 4 | Scaled Dot-Product Attention with equation cards, grid-aligned arrows, and rounded bypass arrow |

## CLI Reference

| Command | Description |
| :--- | :--- |
| `./animator init [--demo]` | Install `.venv`, Manim, Kokoro-82M weights, and TinyTeX (pass `--demo` to render `example-demo`) |
| `./animator doctor` | Verify macOS, Python packages, `ffmpeg`, LaTeX, and model weights |
| `./animator new <project>` | Create `context/<project>/` for your paper inputs |
| `./animator validate <project>` | Check `narration_script.py` beats/pronunciations and AST-check `MainScene` (alias: `check`) |
| `./animator demo [options]` | Render the bundled `example-demo` project |
| `./animator build <project> [options]` | Render a project (`--draft\|-ql`, `--medium\|-qm`, `--hd\|-qh`, `--silent`, `--voice [preset]`, `--force`, `--open`) |
| `./animator frames <project> [options]` | Extract PNG frames for QA (`--silent`, `--voice [preset]`, `--interval N`, `--srt <path>`, `--open`) |
| `./animator list` | List projects, beat counts, scripts, scenes, and rendered videos |
| `./animator voices` | List supported Kokoro-82M voice presets |
| `./animator say "<text>" [options]` | Preview phonemes or audition a line (`--voice`, `--speed`, `--phonemes-only`, `--play`) |
| `./animator update [--check]` | Check for and install updates from GitHub Releases |
| `./animator --version` | Print installed version |

*Tip: activate `.venv` (`source .venv/bin/activate`) or symlink `./animator` to `~/.local/bin/animator` to run `animator` without `./`.*

## Narration & Visual Helpers

- **Smart pronunciation (`engine/pronunciation.py`)**: automatically disambiguates letter `A` vs. article `a` (`Point A to Point B`), expands math/abbreviations (`4x4`, `10^-4`, `1e-4`, `O(n^2)`, `≈`, `≤`, `≥`, `∈`, `et al.`, `w.r.t.`, `i.i.d.`, `vs.`), and applies built-in ML/math IPA overrides (`LaTeX`, `arXiv`, `RoBERTa`, `Frobenius`, `BERT`, `ResNet`, `softmax`, etc.).
- **Fine control**: use `[pause:0.4]` for explicit silence, inline IPA like `[read](/ɹˈɛd/)`, or a `PRONUNCIATIONS = {...}` dict in `narration_script.py`. Test tricky lines fast with `./animator say "..." --phonemes-only`.
- **3b1b primitives (`engine/primitives.py`)**: `make_matrix_grid`, `make_arrow`, `make_bypass_arrow`, `make_chip`, `make_title_header`, `make_equation_box`, `make_layer_block`, `make_bar_chart`, and `fit_to_frame`.

## Voice Presets

| Preset | Voice profile | Speed |
| :--- | :--- | :---: |
| `male` | Professional, youthful American male (`am_michael` + `am_echo`, default) | 0.95 |
| `male-energetic` | Energetic younger American male (`am_puck`) | 0.92 |
| `male-deep` | Deeper documentary American male (`am_michael` + `am_fenrir`) | 0.95 |
| `female` | Warm, conversational American female (`af_heart` + `af_bella`) | 0.95 |
| `british-male` | Crisp British male (`bm_george`) | 0.94 |
| `british-female` | Warm British female (`bf_emma`) | 0.95 |

## Updating

`./animator` checks GitHub Releases at most once every 24 hours and prints a notice when a newer release is available (set `PAPER_ANIMATOR_NO_UPDATE_CHECK=1` to disable). Run `./animator update` to pull new releases, or click **Watch → Custom → Releases** on GitHub to get email notifications.

## Project Layout

```text
paper-animator/
├── animator              # Plug-and-play CLI entry point
├── AGENTS.md             # Agent instructions and quality rules
├── .agents/skills/       # /setup-env, /create-script, /generate-video, /add-voice
├── context/              # Your paper inputs (one subfolder per project)
├── projects/             # Bundled demos + your generated scripts, scenes, MP4s, and SRTs
├── engine/               # PaperScene, 3b1b primitives, pronunciation & Kokoro TTS pipeline
├── scripts/              # setup.sh, build.sh, extract_frames.py
└── tests/                # Unit tests (CLI, voice, pronunciation, frame extraction)
```

Supports **macOS** (`Darwin`). Downloaded toolchains and renders (`.venv/`, `.tinytex/`, `models/`, `projects/*/media/`, `projects/*/audio/`) stay local and gitignored.

## License

MIT License — see [LICENSE](LICENSE). Copyright © 2026 Zeyad Ahmed.
