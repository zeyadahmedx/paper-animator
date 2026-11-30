---
name: generate-video
description: Builds projects/<project>/animation.py from narration_script.py, renders a draft in Manim, visually inspects extracted PNG frames for overlaps or clipping, and renders high quality. Use when the user invokes /generate-video or wants to build or revise an animation.
---

# Generate Video

Build `projects/<project>/animation.py` as a clean 3Blue1Brown-style Manim `PaperScene` and verify its visual layout before rendering high quality.

## Workflow

1. Read `projects/<project>/narration_script.py` (and reference `context/<project>/` figures or formulas if exact details are needed). If `narration_script.py` does not exist yet, tell the user or run `/create-script` logic first.
2. Write `projects/<project>/animation.py`:
   - Define `class MainScene(PaperScene):` (never duplicate TTS logic; inherit `engine.scene.PaperScene`).
   - Reuse helpers from `engine.primitives` (`BG_COLOR`, `SURFACE_BG`, `TEXT_MUTED`, `make_matrix_grid`, `make_arrow`, `make_bypass_arrow`, `make_chip`).
   - Wrap every beat with `with self.speak("<beat_id>", post_hold=0.35):` matching IDs in `narration_script.py` verbatim.
   - Inside `with self.speak(...):`, pace animations smoothly across beats and call `self.clear_all()` cleanly between distinct scenes.
   - Keep strong spatial discipline: use `arrange(..., buff=0.35)`, keep safe margins inside the 14.2 x 8.0 frame (`scale_to_fit_width` or `to_edge(buff=0.45)`), keep consistent color semantics per concept across the whole video, and keep long explanations animated rather than holding a static frame for >6 seconds.
3. Draft render & visual QA:
   - Run `./animator build <project> --draft --silent`
   - Extract evenly spaced draft frames via `./animator frames <project> --silent --interval 3.0 --out /tmp/pa_frames_<project>`
   - Inspect extracted PNG frames with your file reader tool to check for overlapping labels, clipped equations, tiny unreadably small text, or awkward static gaps. Fix layout bugs immediately and re-render `--draft`.
4. Render final silent video once `--draft` frames look clean:
   - Run `./animator build <project> --hd --silent` (or ask the user if they want `/add-voice` directly in `--hd`).
5. Share clickable links to `animation.py` and the rendered `.mp4`.
