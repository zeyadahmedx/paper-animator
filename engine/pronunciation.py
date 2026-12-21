"""Pronunciation normalization, letter-A disambiguation, and IPA splicing for Kokoro-82M."""

from __future__ import annotations

import math
import re
from typing import Any

# Words that commonly introduce a letter label ("Point A", "Matrix A", "Step A", etc.)
_LABEL_NOUNS = frozenset(
    {
        "point",
        "node",
        "vertex",
        "edge",
        "matrix",
        "vector",
        "tensor",
        "scalar",
        "variable",
        "constant",
        "parameter",
        "layer",
        "block",
        "head",
        "module",
        "stage",
        "step",
        "phase",
        "path",
        "route",
        "branch",
        "case",
        "option",
        "choice",
        "variant",
        "version",
        "model",
        "agent",
        "method",
        "algorithm",
        "system",
        "policy",
        "group",
        "cluster",
        "class",
        "category",
        "type",
        "tier",
        "level",
        "grade",
        "set",
        "subset",
        "space",
        "domain",
        "region",
        "zone",
        "area",
        "box",
        "cell",
        "slot",
        "column",
        "row",
        "axis",
        "plane",
        "line",
        "curve",
        "circle",
        "angle",
        "side",
        "corner",
        "part",
        "section",
        "chapter",
        "appendix",
        "figure",
        "table",
        "panel",
        "plot",
        "chart",
        "graph",
        "tree",
        "list",
        "array",
        "sequence",
        "string",
        "token",
        "word",
        "symbol",
        "letter",
        "state",
        "action",
        "event",
        "signal",
        "channel",
        "port",
        "key",
        "value",
        "input",
        "output",
        "query",
        "stream",
        "server",
        "client",
        "worker",
        "host",
        "user",
        "player",
        "team",
        "task",
        "test",
        "sample",
        "example",
        "trial",
        "run",
        "experiment",
        "hypothesis",
        "theorem",
        "lemma",
        "proof",
        "equation",
        "formula",
        "function",
        "operator",
        "metric",
        "score",
        "loss",
        "term",
        "factor",
        "weight",
        "bias",
        "index",
        "rank",
        "mode",
        "vitamin",
        "plan",
        "track",
        "end",
        "pole",
        "terminal",
        "source",
        "target",
        "base",
        "root",
        "leaf",
        "unit",
        "core",
        "chip",
        "device",
        "sensor",
        "frame",
        "window",
        "buffer",
        "queue",
        "stack",
        "pool",
        "ring",
        "grid",
        "mesh",
        "patch",
        "chunk",
        "slice",
        "band",
        "beam",
        "ray",
        "wave",
        "field",
        "charge",
        "mass",
        "body",
        "object",
        "particle",
        "atom",
        "molecule",
        "gene",
        "protein",
        "strand",
        "site",
        "pair",
        "note",
        "chord",
    }
)

_A_VERBS_AND_MATH = frozenset(
    {
        "is",
        "was",
        "are",
        "were",
        "be",
        "has",
        "had",
        "equals",
        "maps",
        "connects",
        "represents",
        "denotes",
        "becomes",
        "yields",
        "gives",
        "holds",
        "contains",
        "exceeds",
        "beats",
        "outperforms",
        "dominates",
        "converges",
        "diverges",
        "scales",
        "grows",
        "shrinks",
        "plus",
        "minus",
        "times",
        "divided",
        "multiplied",
        "squared",
        "cubed",
        "transpose",
    }
)

# Default IPA lexicon for technical, math, and ML terms often misread by espeak.
CASE_SENSITIVE_LEXICON: dict[str, str] = {
    "LaTeX": "lˈɑːtɛk",
    "arXiv": "ˈɑːɹkaɪv",
    "LLaMA": "lˈɑːmə",
    "Qwen": "kwˈɛn",
    "RoBERTa": "ɹoʊbˈɜːɾə",
    "BERT": "bˈɜːt",
    "ResNet": "ɹˈɛznɛt",
    "ViT": "vˌiːaɪtˈiː",
    "CUDA": "kˈuːdə",
    "ReLU": "ɹˈeɪluː",
    "GeLU": "dʒˈɛluː",
    "GELU": "dʒˈɛluː",
    "SiLU": "sˈaɪluː",
    "SwiGLU": "swˈɪɡluː",
    "LoRA": "lˈɔːɹə",
    "PyTorch": "pˈaɪtɔːɹtʃ",
    "GPT": "dʒˌiːpiːtˈiː",
    "NLP": "ˌɛnɛlpˈiː",
    "GAN": "ɡˈæn",
    "GANs": "ɡˈænz",
    "VAE": "vˌiːeɪˈiː",
    "BLEU": "blˈuː",
    "ROUGE": "ɹˈuːʒ",
    "CLIP": "klˈɪp",
    "PaLM": "pˈɑːm",
}

CASE_INSENSITIVE_LEXICON: dict[str, str] = {
    "eigenvalue": "ˈaɪɡənvˌæljuː",
    "eigenvalues": "ˈaɪɡənvˌæljuːz",
    "eigenvector": "ˈaɪɡənvˌɛktɚ",
    "eigenvectors": "ˈaɪɡənvˌɛktɚz",
    "frobenius": "fɹoʊbˈiːniəs",
    "cauchy": "kˈoʊʃi",
    "euler": "ˈɔɪlɚ",
    "fourier": "fˈʊɹieɪ",
    "gaussian": "ɡˈaʊsiən",
    "laplacian": "ləplˈɑːsiən",
    "markov": "mˈɑːɹkɔf",
    "dirichlet": "dˈɪɹɪʃleɪ",
    "leibniz": "lˈaɪbnɪts",
    "riemann": "ɹˈiːmɑːn",
    "riemannian": "ɹiːmˈɑːniən",
    "poincare": "pwænkɑːɹˈeɪ",
    "poincaré": "pwænkɑːɹˈeɪ",
    "bayes": "bˈeɪz",
    "bayesian": "bˈeɪʒən",
    "jacobian": "dʒəkˈoʊbiən",
    "hessian": "hˈɛʃən",
    "wasserstein": "vˈɑːsɚʃtaɪn",
    "hadamard": "hˈædəmɑːɹd",
    "kronecker": "kɹˈoʊnɛkɚ",
    "cholesky": "ʃəlˈɛski",
    "hermitian": "hɜːmˈɪʃən",
    "toeplitz": "tˈoʊplɪts",
    "softmax": "sˈɔftmæks",
    "softmaxed": "sˈɔftmækst",
    "logit": "lˈoʊdʒɪt",
    "logits": "lˈoʊdʒɪts",
    "argmax": "ˈɑːɹɡmæks",
    "argmin": "ˈɑːɹɡmɪn",
    "lagrangian": "ləɡɹˈɑːndʒiən",
    "hamiltonian": "hˌæməltˈoʊniən",
    "bernoulli": "bɚnˈuːli",
    "poisson": "pwɑːsˈɔːn",
    "hilbert": "hˈɪlbɚt",
    "banach": "bˈɑːnɑːk",
    "chebyshev": "tʃˈɛbɪʃɛf",
    "mahalanobis": "mˌɑːhɑːlənˈoʊbɪs",
    "kalman": "kˈɑːlmən",
    "levenshtein": "lˈɛvənʃtaɪn",
    "kullback": "kˈʊlbæk",
    "leibler": "lˈaɪblɚ",
    "jensen": "dʒˈɛnsən",
    "shannon": "ʃˈænən",
}

MAX_PAUSE_SECONDS = 5.0

_PAUSE_RE = re.compile(r"\[pause:([^\]]*)\]", re.IGNORECASE)
_UNCLOSED_PAUSE_RE = re.compile(r"\[pause:(?![^\[\]]*\])", re.IGNORECASE)
_INLINE_IPA_RE = re.compile(r"\[([^\]]+)\]\(/([^/]+)/\)")
_EMPTY_IPA_RE = re.compile(r"\[([^\]]*)\]\(/\s*/\)")
_UNCLOSED_IPA_RE = re.compile(r"\[[^\]]+\]\(/(?![^)]*/\))[^)]*\)?")
_LETTER_A_RE = re.compile(r"(?<![A-Za-z0-9_])A('s)?(?![A-Za-z0-9_])")
_PAIRED_CONNECTOR_RE = re.compile(
    r"^\s*(?:to|and|or|versus|vs\.?|through|into|onto|plus|minus|times|over)\s+[B-Z]\b"
)
_MATH_RELATION_RE = re.compile(
    r"^\s*(?:less than or equal to|greater than or equal to|not equal to|"
    r"proportional to|subset of|approximately|not in|in)\b",
    re.IGNORECASE,
)

_ATTACH_LEFT_PUNCT = set(",.;:!?)]}”’\"")
_ATTACH_RIGHT_PUNCT = set("([{“‘\"")
_OPENING_DELIMS = set("\"'“‘(")
_CLOSING_DELIMS = set("\"'”’)")
_CLAUSE_BOUNDARY_CHARS = set(".!?:;\n")


def parse_pause_segments(text: str) -> list[tuple[str, str | float]]:
    """Split text on [pause:X] markers into ('speech', str) and ('pause', float) items."""
    segments: list[tuple[str, str | float]] = []
    pos = 0
    for match in _PAUSE_RE.finditer(text):
        chunk = text[pos : match.start()].strip()
        if chunk:
            segments.append(("speech", chunk))
        pos = match.end()
        raw_val = match.group(1).strip()
        try:
            parsed = float(raw_val)
        except ValueError:
            continue
        if not math.isfinite(parsed):
            continue
        seconds = max(0.0, min(MAX_PAUSE_SECONDS, parsed))
        if seconds > 0.0:
            segments.append(("pause", seconds))
    tail = text[pos:].strip()
    if tail:
        segments.append(("speech", tail))
    return segments


def validate_tts_text(text: str) -> list[str]:
    """Return warning messages for common markup pitfalls in raw tts_text."""
    warnings: list[str] = []

    for match in _UNCLOSED_PAUSE_RE.finditer(text):
        warnings.append(f"Unclosed pause tag near position {match.start()}: {text[match.start():match.start()+20]!r}")

    for match in _PAUSE_RE.finditer(text):
        raw_val = match.group(1).strip()
        if not raw_val:
            warnings.append("Empty pause duration in [pause:] tag.")
            continue
        try:
            parsed = float(raw_val)
        except ValueError:
            warnings.append(f"Invalid pause duration in [pause:{raw_val}].")
            continue
        if not math.isfinite(parsed):
            warnings.append(f"Non-finite pause duration in [pause:{raw_val}].")
        elif parsed < 0.0:
            warnings.append(f"Negative pause duration in [pause:{raw_val}]; it will be skipped.")
        elif parsed > MAX_PAUSE_SECONDS:
            warnings.append(
                f"Pause duration [pause:{raw_val}] exceeds {MAX_PAUSE_SECONDS:.1f}s and will be clamped."
            )

    for match in _EMPTY_IPA_RE.finditer(text):
        warnings.append(f"Empty IPA override in {match.group(0)!r}.")

    for match in _UNCLOSED_IPA_RE.finditer(text):
        warnings.append(f"Unclosed or malformed inline IPA tag: {match.group(0)!r}.")

    return warnings


def normalize_math_and_abbrevs(text: str) -> str:
    """Expand common math notation, arrows, dimensions, scales, and abbreviations."""
    out = re.sub(r"\s*(?:->|→|=>|⇒)\s*", " to ", text)
    out = re.sub(r"\bA/B\b", "A B", out)

    # Match an abbreviation's optional trailing dot only at a true boundary (never
    # backtracking to leave a stray '.' before "'s", "/", or word characters).
    abbrev_end = r"(?:\.(?=\s|$|[,;:)'’\"])|(?=\s|$|[,;:)]))"
    out = re.sub(rf"\bvs{abbrev_end}", "versus", out, flags=re.IGNORECASE)
    out = re.sub(r"\be\.g\.,?", "for example,", out, flags=re.IGNORECASE)
    out = re.sub(r"\bi\.e\.,?", "that is,", out, flags=re.IGNORECASE)
    out = re.sub(r"\bet\s+al\.[’']s\b", "and others'", out, flags=re.IGNORECASE)
    out = re.sub(rf"\bet\s+al{abbrev_end}", "and others", out, flags=re.IGNORECASE)
    out = re.sub(rf"\bw\.r\.t{abbrev_end}", "with respect to", out, flags=re.IGNORECASE)
    out = re.sub(
        rf"\bi\.i\.d{abbrev_end}",
        "independent and identically distributed",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(rf"\bs\.t{abbrev_end}", "such that", out, flags=re.IGNORECASE)
    out = re.sub(r"\beqs\.(?=\()", "equations ", out, flags=re.IGNORECASE)
    out = re.sub(r"\beqs\.(?=\s|$|[,.;:)])", "equations", out, flags=re.IGNORECASE)
    out = re.sub(r"\beq\.(?=\()", "equation ", out, flags=re.IGNORECASE)
    out = re.sub(r"\beq\.(?=\s|$|[,.;:)])", "equation", out, flags=re.IGNORECASE)
    out = re.sub(r"\bfigs\.(?=\()", "figures ", out, flags=re.IGNORECASE)
    out = re.sub(r"\bfigs\.(?=\s|$|[,.;:)])", "figures", out, flags=re.IGNORECASE)
    out = re.sub(r"\bfig\.(?=\()", "figure ", out, flags=re.IGNORECASE)
    out = re.sub(r"\bfig\.(?=\s|$|[,.;:)])", "figure", out, flags=re.IGNORECASE)

    out = re.sub(r"\bO\(([A-Za-z])\s*\^\s*2\)", r"big O of \1 squared", out)
    out = re.sub(r"\bO\(([A-Za-z])\s*\^\s*3\)", r"big O of \1 cubed", out)
    out = re.sub(r"\bO\(([A-Za-z])\s+log\s+([A-Za-z])\)", r"big O of \1 log \2", out)
    out = re.sub(r"\bO\(([A-Za-z1])\)", r"big O of \1", out)

    # Common Unicode math symbols (collapse surrounding whitespace afterward)
    out = re.sub(r"-\s*∞", " negative infinity ", out)
    for symbol, spoken in (
        ("≈", "approximately"),
        ("≤", "less than or equal to"),
        ("≥", "greater than or equal to"),
        ("≠", "not equal to"),
        ("±", "plus or minus"),
        ("∝", "proportional to"),
        ("∈", "in"),
        ("∉", "not in"),
        ("⊂", "subset of"),
        ("∀", "for all"),
        ("∃", "there exists"),
        ("∑", "sum"),
        ("∞", "infinity"),
    ):
        out = out.replace(symbol, f" {spoken} ")

    # Scientific notation: 1e-4, 1.5e-5, 2.5E+10, 3e8
    out = re.sub(r"\b(\d+(?:\.\d+)?)[eE]\+(\d+)\b", r"\1 times 10 to the \2", out)
    out = re.sub(r"\b(\d+(?:\.\d+)?)[eE]-(\d+)\b", r"\1 times 10 to the minus \2", out)
    out = re.sub(r"\b(\d+(?:\.\d+)?)[eE](\d+)\b", r"\1 times 10 to the \2", out)

    # Exponents (supporting braced and decimal forms)
    out = re.sub(
        r"(\d+(?:\.\d+)?)\s*\^\s*\{\s*-\s*(\d+(?:\.\d+)?)\s*\}",
        r"\1 to the minus \2",
        out,
    )
    out = re.sub(r"(\d+(?:\.\d+)?)\s*\^\s*\{\s*2\s*\}", r"\1 squared", out)
    out = re.sub(r"(\d+(?:\.\d+)?)\s*\^\s*\{\s*3\s*\}", r"\1 cubed", out)
    out = re.sub(
        r"(\d+(?:\.\d+)?)\s*\^\s*\{\s*(\d+(?:\.\d+)?)\s*\}",
        r"\1 to the \2",
        out,
    )
    out = re.sub(r"(\d+(?:\.\d+)?)\s*\^\s*-\s*(\d+(?:\.\d+)?)", r"\1 to the minus \2", out)
    out = re.sub(r"(\d+(?:\.\d+)?)\s*\^\s*2(?![\d]|\.\d)", r"\1 squared", out)
    out = re.sub(r"(\d+(?:\.\d+)?)\s*\^\s*3(?![\d]|\.\d)", r"\1 cubed", out)
    out = re.sub(r"(\d+(?:\.\d+)?)\s*\^\s*(\d+(?:\.\d+)?)", r"\1 to the \2", out)

    out = re.sub(r"\b(\d+(?:\.\d+)?)\s*[x×]\s*(\d+(?:\.\d+)?)\b", r"\1 by \2", out)
    out = re.sub(
        r"\b(\d+(?:\.\d+)?)\s*[x×](?=\s+(?:faster|slower|larger|smaller|more|less|"
        r"bigger|higher|lower|speedup|improvement|reduction|compression|cheaper|better)\b)",
        r"\1 times",
        out,
        flags=re.IGNORECASE,
    )

    out = re.sub(r"\b(\d+(?:\.\d+)?)B\b", r"\1 billion", out)
    out = re.sub(r"\b(\d+(?:\.\d+)?)M\b", r"\1 million", out)
    out = re.sub(r"\b(\d+(?:\.\d+)?)T\b", r"\1 trillion", out)

    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"[ \t]+([,.;:!?)\]}])", r"\1", out)
    out = re.sub(r"([(\[{])[ \t]+", r"\1", out)
    if text and not text[0].isspace():
        out = out.lstrip(" \t")
    if text and not text[-1].isspace():
        out = out.rstrip(" \t")
    return out


def _is_all_caps_phrase(text: str) -> bool:
    letters = [ch for ch in text if ch.isalpha()]
    return len(letters) > 4 and all(ch.isupper() for ch in letters)


def _is_clause_initial(prefix: str, has_prior_ipa: bool) -> bool:
    stripped = prefix.rstrip()
    if not stripped:
        return not has_prior_ipa
    last = stripped[-1]
    if last in _CLAUSE_BOUNDARY_CHARS:
        return True
    if last in _OPENING_DELIMS:
        before_delim = stripped[:-1].rstrip()
        if not before_delim:
            return not has_prior_ipa
        return before_delim[-1] in _CLAUSE_BOUNDARY_CHARS
    return False


def _should_speak_a_as_letter(
    prefix: str,
    suffix: str,
    has_prior_ipa: bool,
) -> bool:
    # Enclosed in quotes or parentheses: "A", 'A', (A)
    if prefix and suffix and prefix[-1] in _OPENING_DELIMS and suffix[0] in _CLOSING_DELIMS:
        return True

    # Preceded by a label/math noun (allowing optional opening quote/paren)
    prev_word_match = re.search(r"([A-Za-z]+)\s*[\"'“‘(]*$", prefix)
    if prev_word_match and prev_word_match.group(1).lower() in _LABEL_NOUNS:
        return True

    # Next token inspection
    next_word_match = re.match(r"^\s*([A-Za-z]+)", suffix)
    next_word = next_word_match.group(1) if next_word_match else ""
    next_non_ws = suffix.lstrip()

    clause_initial = _is_clause_initial(prefix, has_prior_ipa)
    if not clause_initial:
        # Mid-sentence uppercase A is almost always a label unless it starts a Title Case noun phrase
        if next_word and re.match(r"^[A-Z][a-z]+$", next_word):
            return False
        return True

    # Clause-initial uppercase A: only treat as letter when followed by label cues
    if not next_non_ws or next_non_ws[0] in ",.;:!?)]}”’\"=<>+-*/":
        return True
    if _PAIRED_CONNECTOR_RE.match(suffix):
        return True
    if _MATH_RELATION_RE.match(suffix):
        return True
    if next_word.lower() in _A_VERBS_AND_MATH:
        return True
    return False


def _split_letter_a(
    runs: list[tuple[str, str]],
) -> list[tuple[str, str]]:
    """Split 'text' runs around disambiguated letter-A occurrences into ('ipa', ...) runs."""
    out: list[tuple[str, str]] = []
    for idx, (kind, chunk) in enumerate(runs):
        if kind != "text" or _is_all_caps_phrase(chunk):
            out.append((kind, chunk))
            continue

        has_prior = idx > 0
        pos = 0
        for match in _LETTER_A_RE.finditer(chunk):
            prefix = chunk[: match.start()]
            suffix = chunk[match.end() :]
            if _should_speak_a_as_letter(prefix, suffix, has_prior_ipa=has_prior or pos > 0):
                before = chunk[pos : match.start()]
                if before:
                    out.append(("text", before))
                ipa = "ˈeɪz" if match.group(1) else "ˈeɪ"
                out.append(("ipa", ipa))
                pos = match.end()
        tail = chunk[pos:]
        if tail:
            out.append(("text", tail))
    return out


def _resolve_custom_pronunciations(
    pronunciations: dict[str, str] | None,
    tokenizer: Any,
    lang: str,
) -> tuple[dict[str, str], dict[str, str]]:
    """Return (case_sensitive_ipa, case_insensitive_ipa) merged with defaults."""
    cs = dict(CASE_SENSITIVE_LEXICON)
    ci = dict(CASE_INSENSITIVE_LEXICON)
    if not pronunciations:
        return cs, ci

    for term, raw_val in pronunciations.items():
        val = str(raw_val).strip()
        if len(val) >= 2 and val.startswith("/") and val.endswith("/"):
            ipa = val[1:-1].strip()
        else:
            ipa = tokenizer.phonemize(val, lang=lang)
        if any(ch.isupper() for ch in term):
            cs[term] = ipa
            ci.pop(term.lower(), None)
        else:
            ci[term.lower()] = ipa
    return cs, ci


def _apply_lexicon(
    runs: list[tuple[str, str]],
    cs_lexicon: dict[str, str],
    ci_lexicon: dict[str, str],
) -> list[tuple[str, str]]:
    """Replace known lexicon terms inside 'text' runs with ('ipa', ...) chunks."""
    all_keys = sorted(
        list(cs_lexicon.keys()) + list(ci_lexicon.keys()),
        key=len,
        reverse=True,
    )
    if not all_keys:
        return runs

    pattern = re.compile(
        r"(?<![A-Za-z0-9_])(" + "|".join(re.escape(k) for k in all_keys) + r")(?![A-Za-z0-9_])",
        re.IGNORECASE,
    )

    out: list[tuple[str, str]] = []
    for kind, chunk in runs:
        if kind != "text":
            out.append((kind, chunk))
            continue

        pos = 0
        for match in pattern.finditer(chunk):
            token = match.group(1)
            ipa = cs_lexicon.get(token)
            if ipa is None:
                # Only match case-insensitive entry if token isn't colliding with another cased key
                ipa = ci_lexicon.get(token.lower())
            if ipa is None:
                continue
            before = chunk[pos : match.start()]
            if before:
                out.append(("text", before))
            out.append(("ipa", ipa))
            pos = match.end()
        tail = chunk[pos:]
        if tail:
            out.append(("text", tail))
    return out


def _phonemize_text_chunk(chunk: str, tokenizer: Any, lang: str) -> str:
    """Phonemize a text chunk while preserving leading/trailing boundary punctuation."""
    if not chunk or not chunk.strip():
        return ""
    stripped = chunk.strip()
    if all(not ch.isalnum() for ch in stripped):
        return "".join(ch for ch in stripped if ch in tokenizer.vocab)

    lead_match = re.match(r"^([^\w\s]+)", stripped)
    trail_match = re.search(r"([^\w\s]+)$", stripped)
    lead = lead_match.group(1) if lead_match else ""
    trail = trail_match.group(1) if trail_match else ""

    core_start = len(lead)
    core_end = len(stripped) - len(trail) if trail else len(stripped)
    core_raw = stripped[core_start:core_end]
    space_after_lead = bool(core_raw) and core_raw[0].isspace()
    space_before_trail = bool(core_raw) and core_raw[-1].isspace()
    core = core_raw.strip()

    phon = tokenizer.phonemize(core, lang=lang) if core else ""
    # Avoid duplicating trailing punctuation if espeak already preserved it
    lead_clean = "".join(ch for ch in lead if ch in tokenizer.vocab)
    trail_clean = "".join(ch for ch in trail if ch in tokenizer.vocab)
    if trail_clean and phon.endswith(trail_clean):
        trail_clean = ""
    if lead_clean and phon.startswith(lead_clean):
        lead_clean = ""

    parts: list[str] = []
    if lead_clean:
        parts.append(lead_clean + (" " if space_after_lead and phon else ""))
    if phon:
        parts.append(phon)
    if trail_clean:
        parts.append((" " if space_before_trail and phon else "") + trail_clean)
    return "".join(parts).strip()


def _stitch_phonemes(chunks: list[str]) -> str:
    """Join phoneme chunks with clean punctuation spacing."""
    pieces: list[str] = []
    for chunk in chunks:
        c = chunk.strip()
        if not c:
            continue
        if not pieces:
            pieces.append(c)
            continue
        prev = pieces[-1]
        if c[0] in _ATTACH_LEFT_PUNCT or prev[-1] in _ATTACH_RIGHT_PUNCT:
            pieces[-1] = f"{prev}{c}"
        else:
            pieces.append(c)
    return " ".join(pieces)


def text_to_phonemes(
    text: str,
    tokenizer: Any,
    lang: str = "en-us",
    pronunciations: dict[str, str] | None = None,
) -> str:
    """Convert raw tts_text (without pause tags) into Kokoro IPA phoneme string."""
    # 1. Split explicit inline overrides [word](/ipa/) first so they aren't altered
    runs: list[tuple[str, str]] = []
    pos = 0
    for match in _INLINE_IPA_RE.finditer(text):
        before = text[pos : match.start()]
        if before:
            runs.append(("text", before))
        runs.append(("ipa", match.group(2).strip()))
        pos = match.end()
    tail = text[pos:]
    if tail:
        runs.append(("text", tail))

    # 2. Normalize math/abbreviations in text runs
    runs = [
        ("text", normalize_math_and_abbrevs(chunk)) if kind == "text" else (kind, chunk)
        for kind, chunk in runs
    ]

    # 3. Disambiguate letter A vs article a
    runs = _split_letter_a(runs)

    # 4. Apply built-in and per-project pronunciation lexicons
    cs_lex, ci_lex = _resolve_custom_pronunciations(pronunciations, tokenizer, lang)
    runs = _apply_lexicon(runs, cs_lex, ci_lex)

    # 5. Phonemize text runs and filter IPA runs to valid vocab characters
    vocab = tokenizer.vocab
    phoneme_chunks: list[str] = []
    for kind, chunk in runs:
        if kind == "ipa":
            cleaned = "".join(ch for ch in chunk if ch in vocab).strip()
            if cleaned:
                phoneme_chunks.append(cleaned)
        else:
            phon = _phonemize_text_chunk(chunk, tokenizer, lang)
            if phon:
                phoneme_chunks.append(phon)

    return _stitch_phonemes(phoneme_chunks)


def build_speech_plan(
    text: str,
    tokenizer: Any,
    lang: str = "en-us",
    pronunciations: dict[str, str] | None = None,
) -> list[tuple[str, str | float]]:
    """Build an ordered plan of ('ipa', phonemes) and ('pause', seconds) segments."""
    plan: list[tuple[str, str | float]] = []
    for kind, val in parse_pause_segments(text):
        if kind == "pause":
            plan.append(("pause", float(val)))
        else:
            ipa = text_to_phonemes(
                str(val),
                tokenizer=tokenizer,
                lang=lang,
                pronunciations=pronunciations,
            )
            if ipa:
                plan.append(("ipa", ipa))
    return plan
