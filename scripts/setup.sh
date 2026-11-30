#!/usr/bin/env bash
set -euo pipefail

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Error: paper-animator currently supports macOS (Darwin) only." >&2
  exit 1
fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${PAPER_ANIMATOR_VENV:-$ROOT_DIR/.venv}"
TINYTEX_DIR="${PAPER_ANIMATOR_TINYTEX:-$ROOT_DIR/.tinytex}"
MODELS_DIR="${PAPER_ANIMATOR_MODELS:-$ROOT_DIR/models}"

# 1. Locate Python 3.10+
PYTHON_BIN="${PYTHON_BIN:-}"
if [[ -z "$PYTHON_BIN" ]]; then
  for candidate in python3.12 python3.11 python3.10 python3; do
    if command -v "$candidate" >/dev/null 2>&1; then
      PYTHON_BIN="$(command -v "$candidate")"
      break
    fi
  done
fi

if [[ -z "$PYTHON_BIN" ]]; then
  echo "Error: Python 3.10+ not found. Install Python 3.12+ and re-run." >&2
  exit 1
fi

"$PYTHON_BIN" -c 'import sys; assert sys.version_info >= (3, 10), f"Need Python 3.10+, found {sys.version}"'

# 2. Ensure native C dependencies for pycairo / manimpango (pkg-config, cairo, pango)
if ! command -v brew >/dev/null 2>&1; then
  for brew_candidate in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    if [[ -x "$brew_candidate" ]]; then
      export PATH="$(dirname "$brew_candidate"):$PATH"
      break
    fi
  done
fi

if ! command -v pkg-config >/dev/null 2>&1 || ! pkg-config --exists cairo pango 2>/dev/null; then
  if command -v brew >/dev/null 2>&1; then
    echo "==> Installing system dependencies via Homebrew (pkg-config, cairo, pango)"
    brew install pkg-config cairo pango
  else
    echo "Error: Missing cairo, pango, or pkg-config required to build pycairo for manim." >&2
    echo "Install Homebrew (https://brew.sh) and run: brew install pkg-config cairo pango" >&2
    exit 1
  fi
fi

echo "==> Setting up Python virtual environment in $VENV_DIR"
if [[ ! -d "$VENV_DIR" ]]; then
  "$PYTHON_BIN" -m venv "$VENV_DIR"
fi
"$VENV_DIR/bin/python" -m pip install --upgrade pip
"$VENV_DIR/bin/pip" install -r "$ROOT_DIR/requirements.txt"

if [[ -x "$ROOT_DIR/animator" ]]; then
  ln -sf "$ROOT_DIR/animator" "$VENV_DIR/bin/animator"
fi

# 3. Ensure ffmpeg is available (PATH, bundled imageio-ffmpeg, or Homebrew)
if [[ ! -x "$VENV_DIR/bin/ffmpeg" ]] && ! command -v ffmpeg >/dev/null 2>&1; then
  FFMPEG_BUNDLED="$("$VENV_DIR/bin/python" -c 'import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())' 2>/dev/null || true)"
  if [[ -n "$FFMPEG_BUNDLED" && -x "$FFMPEG_BUNDLED" ]]; then
    ln -sf "$FFMPEG_BUNDLED" "$VENV_DIR/bin/ffmpeg"
    echo "==> Linked ffmpeg -> $FFMPEG_BUNDLED"
  elif command -v brew >/dev/null 2>&1; then
    echo "==> Installing ffmpeg via Homebrew"
    brew install ffmpeg
  else
    echo "Warning: ffmpeg not found. Install with 'brew install ffmpeg'." >&2
  fi
fi

# 4. Install portable TinyTeX + required LaTeX packages into .tinytex/
TBIN="$TINYTEX_DIR/bin/universal-darwin"
if [[ ! -x "$TBIN/tlmgr" ]]; then
  echo "==> Downloading portable TinyTeX into $TINYTEX_DIR"
  TMP_ARCHIVE="$(mktemp /tmp/tinytex.XXXXXX)"
  trap 'rm -f "$TMP_ARCHIVE"' EXIT
  curl -fL --retry 3 -o "$TMP_ARCHIVE" \
    "https://github.com/rstudio/tinytex-releases/releases/download/daily/TinyTeX-1-darwin.tar.xz"
  rm -rf "$TINYTEX_DIR"
  mkdir -p "$TINYTEX_DIR"
  tar -xJf "$TMP_ARCHIVE" --strip-components=1 -C "$TINYTEX_DIR"
fi

echo "==> Installing required LaTeX packages for Manim MathTex"
"$TBIN/tlmgr" install \
  dvisvgm standalone preview doublestroke setspace rsfs relsize \
  ragged2e physics tipa wasysym xcolor amsmath amsfonts babel-english \
  cm-super microtype adjustbox booktabs >/dev/null

# 5. Download Kokoro-82M ONNX weights into models/
mkdir -p "$MODELS_DIR"
KOKORO_BASE="https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
if [[ ! -f "$MODELS_DIR/kokoro-v1.0.onnx" ]]; then
  echo "==> Downloading kokoro-v1.0.onnx"
  curl -fL --retry 3 -o "$MODELS_DIR/kokoro-v1.0.onnx" "$KOKORO_BASE/kokoro-v1.0.onnx"
fi
if [[ ! -f "$MODELS_DIR/voices-v1.0.bin" ]]; then
  echo "==> Downloading voices-v1.0.bin"
  curl -fL --retry 3 -o "$MODELS_DIR/voices-v1.0.bin" "$KOKORO_BASE/voices-v1.0.bin"
fi

# 6. Smoke test imports
"$VENV_DIR/bin/python" -c "import manim, kokoro_onnx, soundfile, srt; print('All dependencies verified.')"
echo "==> Setup complete."
echo "Next: try './animator demo --open' or start a project with './animator new my-paper'"
