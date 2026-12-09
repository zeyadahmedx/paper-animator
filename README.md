# paper-animator

[![Latest Release](https://img.shields.io/github/v/release/zeyadahmedx/paper-animator)](https://github.com/zeyadahmedx/paper-animator/releases/latest)

Turn academic papers, LaTeX, figures, and code into 3Blue1Brown-style Manim videos with optional Kokoro-82M voiceover on macOS.

<p align="center">
  <img src="assets/demo.gif" alt="paper-animator example demo" width="720" />
</p>

> [!WARNING]
> **Beta Disclaimer:** `paper-animator` is currently a **beta version** under active development and was orchestrated by **Gemini 4 Neon**. Features, CLI flags, and generated scripts/animations may change, and outputs should be reviewed for technical and visual accuracy.

## Quick Start

Requires macOS with Python 3.10+ and [Homebrew](https://brew.sh) (used by `./animator init` to install `pkg-config`, `cairo`, `pango`, and `ffmpeg` if not already present).

```bash
# 1. One-time macOS setup (.venv, Manim, Kokoro-82M weights, TinyTeX)
./animator init

# 2. Render and open the bundled demo
./animator demo --open
```

## Create a Video From Your Paper

1. **Create a project folder:**
   ```bash
   ./animator new my-paper
   ```
2. **Add your sources:** drop `.pdf`, `.tex`, figures, or code into `context/my-paper/`.
3. **Generate & render:** ask your AI coding agent in plain English (*"Create a narrated video for `my-paper`"*), or run step-by-step with `/create-script`, `/generate-video`, and `/add-voice`.

> [!NOTE]
> Agent skills live in `.agents/skills/` and load automatically in supported coding agents, so plain-English requests work out of the box.

## CLI Reference

```bash
./animator init [--demo]              # Install local toolchain (pass --demo to render example-demo)
./animator doctor                     # Verify macOS, Python packages, ffmpeg, LaTeX, and weights
./animator new <project>              # Create context/<project>/
./animator demo [options]             # Render bundled example-demo
./animator build <project> [options]  # Render project (--draft|-ql, --medium|-qm, --hd|-qh, --silent, --voice [preset], --force, --open)
./animator frames <project> [options] # Extract PNG frames for QA (--silent, --voice [preset], --interval N, --open)
./animator list                       # List projects and rendered outputs
./animator voices                     # List Kokoro voice presets
./animator say "<text>" [options]     # Preview phonemes or audition a line (--voice, --speed, --phonemes-only, --play)
./animator update [--check]           # Check for and install updates from GitHub Releases
./animator --version                  # Print installed version
```

*Tip: activate `.venv` (`source .venv/bin/activate`) or symlink `./animator` to `~/.local/bin/animator` to run `animator` without `./`.*

## Updating

`./animator` checks GitHub Releases at most once every 24 hours and prints a notice when a newer release is available (set `PAPER_ANIMATOR_NO_UPDATE_CHECK=1` to disable). Run `./animator update` to pull new releases, or click **Watch → Custom → Releases** on GitHub to get email notifications.

## Voice Presets

| Preset | Voice profile | Speed |
| :--- | :--- | :--- |
| `male` | Professional, youthful American male (`am_michael` + `am_echo`, default) | 0.95 |
| `male-energetic` | Energetic younger American male (`am_puck`) | 0.92 |
| `male-deep` | Deeper documentary American male (`am_michael` + `am_fenrir`) | 0.95 |
| `female` | Warm, conversational American female (`af_heart` + `af_bella`) | 0.95 |
| `british-male` | Crisp British male (`bm_george`) | 0.94 |
| `british-female` | Warm British female (`bf_emma`) | 0.95 |

## Layout

```text
paper-animator/
├── animator              # Plug-and-play CLI entry point
├── AGENTS.md             # Agent instructions and quality rules
├── .agents/skills/       # /setup-env, /create-script, /generate-video, /add-voice
├── context/              # Your paper inputs (one subfolder per project)
├── projects/             # Generated narration_script.py, animation.py, MP4s, and SRTs
├── engine/               # Shared PaperScene, 3b1b primitives, Kokoro TTS pipeline
└── scripts/              # setup.sh, build.sh, extract_frames.py
```

Supports **macOS** (`Darwin`). Downloaded toolchains and renders (`.venv/`, `.tinytex/`, `models/`, `projects/*/media/`, `projects/*/audio/`) stay local and gitignored.

## License

MIT License — see [LICENSE](LICENSE). Copyright © 2026 Zeyad Ahmed.
