#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <project> [-ql|-qm|-qh] [--silent|--voice [preset]] [--force]" >&2
  exit 1
fi

PROJECT="$1"
shift

QUALITY="-ql"
AUDIO_MODE="silent"
VOICE_PRESET="male"
FORCE_SYNTH=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    -ql|-qm|-qh|-qp|-qk)
      QUALITY="$1"
      shift
      ;;
    --silent)
      AUDIO_MODE="silent"
      shift
      ;;
    --voice)
      AUDIO_MODE="voice"
      if [[ $# -ge 2 && "$2" != -* ]]; then
        VOICE_PRESET="$2"
        shift 2
      else
        VOICE_PRESET="male"
        shift
      fi
      ;;
    --force)
      FORCE_SYNTH=1
      shift
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

if [[ "$AUDIO_MODE" == "voice" && -z "${VOICE_PRESET//[[:space:]]/}" ]]; then
  echo "Error: Voice preset must not be empty." >&2
  exit 1
fi

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROJ_DIR="$ROOT_DIR/projects/$PROJECT"
SCENE_FILE="$PROJ_DIR/animation.py"
SCRIPT_FILE="$PROJ_DIR/narration_script.py"
AUDIO_DIR="$PROJ_DIR/audio/$VOICE_PRESET"

VENV_DIR="${PAPER_ANIMATOR_VENV:-$ROOT_DIR/.venv}"
TINYTEX_DIR="${PAPER_ANIMATOR_TINYTEX:-$ROOT_DIR/.tinytex}"
MODELS_DIR="${PAPER_ANIMATOR_MODELS:-$ROOT_DIR/models}"

if [[ ! -f "$SCENE_FILE" ]]; then
  echo "Error: Project scene not found at $SCENE_FILE" >&2
  exit 1
fi

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
  echo "Error: Virtual environment not found at $VENV_DIR. Run ./animator init first." >&2
  exit 1
fi

TINYTEX_BIN=""
if [[ -d "$TINYTEX_DIR/bin/universal-darwin" ]]; then
  TINYTEX_BIN="$TINYTEX_DIR/bin/universal-darwin"
elif [[ -d "$TINYTEX_DIR/bin" ]]; then
  for candidate in "$TINYTEX_DIR"/bin/*; do
    if [[ -d "$candidate" && -x "$candidate/dvisvgm" ]]; then
      TINYTEX_BIN="$candidate"
      break
    fi
  done
fi
if [[ -n "$TINYTEX_BIN" ]]; then
  export PATH="$TINYTEX_BIN:$PATH"
fi
export PATH="$VENV_DIR/bin:$PATH"
export PYTHONPATH="$ROOT_DIR${PYTHONPATH:+:$PYTHONPATH}"

case "$QUALITY" in
  -ql) RES_DIR="480p15" ;;
  -qm) RES_DIR="720p30" ;;
  -qh) RES_DIR="1080p60" ;;
  -qp) RES_DIR="1440p60" ;;
  -qk) RES_DIR="2160p60" ;;
esac

RAW_MP4="$PROJ_DIR/media/videos/animation/$RES_DIR/MainScene.mp4"

if [[ "$AUDIO_MODE" == "voice" ]]; then
  if [[ ! -f "$SCRIPT_FILE" ]]; then
    echo "Error: Narration script required for --voice mode: $SCRIPT_FILE" >&2
    exit 1
  fi
  echo "==> Synthesizing Kokoro voiceover ($VOICE_PRESET)..."
  SYNTH_ARGS=(
    --script "$SCRIPT_FILE"
    --out-dir "$AUDIO_DIR"
    --models-dir "$MODELS_DIR"
    --voice "$VOICE_PRESET"
  )
  if [[ "$FORCE_SYNTH" -eq 1 ]]; then
    SYNTH_ARGS+=(--force)
  fi
  "$VENV_DIR/bin/python" -m engine.voice "${SYNTH_ARGS[@]}"

  export PAPER_ANIMATOR_MANIFEST="$AUDIO_DIR/manifest.json"
  export PAPER_ANIMATOR_SCRIPT="$SCRIPT_FILE"
  export PAPER_ANIMATOR_SRT_OUT="$PROJ_DIR/${PROJECT}_${VOICE_PRESET}.srt"
  OUT_MP4="$PROJ_DIR/${PROJECT}_${VOICE_PRESET}.mp4"
else
  unset PAPER_ANIMATOR_MANIFEST || true
  if [[ -f "$SCRIPT_FILE" ]]; then
    export PAPER_ANIMATOR_SCRIPT="$SCRIPT_FILE"
  else
    unset PAPER_ANIMATOR_SCRIPT || true
  fi
  unset PAPER_ANIMATOR_SRT_OUT || true
  OUT_MP4="$PROJ_DIR/${PROJECT}_silent.mp4"
fi

echo "==> Rendering MainScene ($QUALITY) in $PROJ_DIR..."
(cd "$PROJ_DIR" && "$VENV_DIR/bin/manim" "$QUALITY" "$SCENE_FILE" MainScene)

if [[ ! -f "$RAW_MP4" ]]; then
  echo "Error: Expected rendered MP4 not found at $RAW_MP4" >&2
  exit 1
fi

if [[ "$AUDIO_MODE" == "voice" ]]; then
  FFMPEG_BIN="$(command -v ffmpeg || true)"
  if [[ -z "$FFMPEG_BIN" ]]; then
    echo "Error: ffmpeg not found for audio mastering." >&2
    exit 1
  fi
  echo "==> Mastering audio track -> $OUT_MP4"
  "$FFMPEG_BIN" -y -hide_banner -loglevel error \
    -i "$RAW_MP4" \
    -c:v copy \
    -af "highpass=f=70,equalizer=f=200:t=q:w=1.2:g=1.4,equalizer=f=3200:t=q:w=1.4:g=1.0,loudnorm=I=-16:TP=-1.5:LRA=11" \
    -c:a aac -b:a 192k -ar 48000 \
    -movflags +faststart \
    "$OUT_MP4"
  echo "Done: $OUT_MP4"
  echo "Captions: $PAPER_ANIMATOR_SRT_OUT"
else
  cp "$RAW_MP4" "$OUT_MP4"
  echo "Done: $OUT_MP4"
fi
