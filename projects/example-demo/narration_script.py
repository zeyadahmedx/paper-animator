"""Example narration script demonstrating silent + Kokoro-82M voiced rendering."""

# Each entry: (beat_id, caption_text, tts_text, silent_duration_seconds)
BEATS = [
    # Visual: Title & spectral energy intuition intro
    (
        "01_intro",
        "Every matrix encodes geometry across its singular values.",
        "Every matrix encodes geometry across its singular values.",
        3.8,
    ),
    # Visual: 4x4 matrix decomposes into rank-1 outer products / singular value bars
    (
        "02_rank_drop",
        "Keeping only the top modes shrinks storage while preserving structure.",
        "Keeping only the top modes shrinks storage while preserving structure.",
        4.2,
    ),
]
