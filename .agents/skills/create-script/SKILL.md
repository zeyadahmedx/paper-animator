---
name: create-script
description: Reads paper sources in context/<project>/ and generates a 3Blue1Brown-style narration_script.py in projects/<project>/. Use when the user invokes /create-script or wants to turn a paper, LaTeX source, PDF, or codebase into a storyboard and script.
---

# Create Narration Script

Transform raw paper materials from `context/<project>/` into a crisp, mathematically accurate storyboard and spoken script in `projects/<project>/narration_script.py`.

## Workflow

1. Inspect `context/<project>/` thoroughly (if `context/<project>/` does not exist yet, tell the user to create it with `./animator new <project>` and add their paper files):
   - Read `.tex` sources, equations, tables, code modules, figures, or `.pdf` text.
   - Verify concrete numbers, dimensions, hyperparameters, and algorithmic claims directly from the source files. Never invent formulas or statistics.
2. Check if any design focus is ambiguous (target runtime, audience depth, or specific sections/variants to highlight). If unclear, ask the user before writing.
3. Author `projects/<project>/narration_script.py` with:
   - A `BEATS` list of 4-tuples: `(beat_id, caption, tts_text, silent_duration_seconds)` (plus clear inline `# Visual:` comments above each beat describing the 3Blue1Brown scene, color coding, transitions, and on-screen LaTeX).
   - **Style guidelines**:
     - Teach visually from first principles: open with a concrete motivating question or failure mode, then build intuition before formal equations.
     - Keep beats concise (1-3 spoken sentences each, typically 3-12 seconds) so visuals stay dynamic and never stall on a frozen slide.
     - Avoid unnecessary em dashes or en dashes in captions and scripts. Use commas, colons, parentheses, or periods instead.
     - Keep `caption` strictly accurate in technical spelling (`RoBERTa`, `Frobenius`, `attention heads`), while tuning `tts_text` for natural pronunciation when needed (e.g., `"Roberta"`, `"Froh-bee-nee-us"`, `"attention-heads"`).
     - Set sensible `silent_duration_seconds` estimates (~2.3 words/second + brief visual pause) so silent renders have natural pacing too.
4. Summarize the proposed beat outline and total estimated runtime to the user, ready for `/generate-video <project>`.
