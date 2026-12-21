"""Four-beat narration script explaining Scaled Dot-Product Attention."""

# Optional project-specific pronunciations merged into engine.pronunciation.
# Values starting and ending with '/' are injected as raw IPA phonemes.
PRONUNCIATIONS: dict[str, str] = {
    "Vaswani": "/vɑːswˈɑːni/",
    "softmax": "/sˈɔːftmæks/",
    "Attn": "attention",
}

# Dict-format beats support id, caption, tts, silent_duration, and optional speed.
BEATS = [
    # Visual: Title header and three projected matrices Q, K, V
    {
        "id": "01_qkv_projection",
        "caption": (
            "In Vaswani et al.'s Transformer, every token projects into three roles: "
            "a query Q, a key K, and a value V."
        ),
        "tts": (
            "In Vaswani et al.'s Transformer, every token projects into three roles: "
            "[pause:0.35] a query Q, a key K, and a value V."
        ),
        "silent_duration": 4.8,
    },
    # Visual: Dot-product compatibility matrix Q K^T scaled by 1 / sqrt(d_k)
    {
        "id": "02_score_scale",
        "caption": (
            "Dot products Q K^T score how well each query matches each key, "
            "then divide by sqrt(d_k) to keep large dimensions from saturating gradients."
        ),
        "tts": (
            "Dot products Q K transpose score how well each query matches each key, "
            "[pause:0.35] then divide by the square root of d sub k so large dimensions "
            "do not saturate gradients."
        ),
        "silent_duration": 5.4,
        "speed": 0.92,
    },
    # Visual: Softmax turns raw score rows into probability weights summing to 1
    {
        "id": "03_softmax_weights",
        "caption": (
            "Softmax turns every row of raw scores into positive attention weights "
            "that sum to 1."
        ),
        "tts": (
            "Softmax turns every row of raw scores into positive attention weights "
            "that sum to 1."
        ),
        "silent_duration": 4.2,
    },
    # Visual: Attention weights multiply V with a bypass path showing value flow
    {
        "id": "04_weighted_sum",
        "caption": (
            "Finally, those weights blend the value vectors V into a context-aware "
            "output matrix for each token."
        ),
        "tts": (
            "Finally, those weights blend the value vectors V into a context-aware "
            "output matrix for each token."
        ),
        "silent_duration": 4.6,
    },
]
