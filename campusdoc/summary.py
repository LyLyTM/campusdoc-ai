"""Extractive summary + keywords for CampusDoc (offline, no AI model).

Sentences are scored by how often their content words recur in the
document (diacritic-folded), with a small bonus for early position.
The output is verbatim sentences from the document, in original order —
nothing is generated or paraphrased, so it is safe to paste into an
abstract draft and edit. Headings, reference-list entries and very
short/long fragments are excluded.
"""
from __future__ import annotations

import re
from collections import Counter

from .parser import fold, parse

_STOP = set(
    "va la cua cac trong mot nhung duoc cho voi nay do thi ma o tren "
    "khi da se co khong nguoi nhu theo ve tu den cung hay hoac neu "
    "the an and of to in is are for on with as by at from this that it".split()
)
_WORD = re.compile(r"[a-z0-9]+")
_SENTENCE = re.compile(r"[^.!?…]+[.!?…]+|[^.!?…]+$")


def _content_words(text: str) -> list[str]:
    return [w for w in _WORD.findall(fold(text))
            if len(w) > 2 and w not in _STOP and not w.isdigit()]


def keywords(text: str, limit: int = 10) -> list[tuple[str, int]]:
    """Most frequent content words (folded form), ties broken by word."""
    counts = Counter(_content_words(text))
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]


def summarize(text: str, max_sentences: int = 5) -> dict:
    """Return {'sentences': [...], 'keywords': [(word, count), ...]}.

    Sentences keep their original wording and order. Returns fewer
    than max_sentences when the document has fewer usable sentences.
    """
    if max_sentences < 1:
        raise ValueError("max_sentences must be at least 1")
    doc = parse(text)
    # Paragraphs under a references heading are bibliography, not prose.
    ref_ranges = []
    for i, heading in enumerate(doc.headings):
        folded = fold(heading.text)
        if "tai lieu tham khao" in folded or "danh muc tham khao" in folded:
            end = (doc.headings[i + 1].line if i + 1 < len(doc.headings)
                   else len(doc.lines) + 1)
            ref_ranges.append((heading.line, end))
    candidates: list[tuple[int, str]] = []  # (paragraph index, sentence)
    for idx, para in enumerate(doc.paragraphs):
        if any(start < para.line < end for start, end in ref_ranges):
            continue
        for raw in _SENTENCE.findall(para.text):
            sentence = " ".join(raw.split())
            words = sentence.split()
            if 6 <= len(words) <= 60:
                candidates.append((idx, sentence))
    if not candidates:
        return {"sentences": [], "keywords": keywords(text)}

    freq = Counter(_content_words(text))
    scored = []
    for pos, (para_idx, sentence) in enumerate(candidates):
        words = _content_words(sentence)
        if not words:
            continue
        score = sum(freq[w] for w in set(words)) / len(words)
        score += 1.0 / (1 + para_idx)  # lead bias: intro states the point
        scored.append((score, pos, sentence))
    chosen = sorted(scored, reverse=True)[:max_sentences]
    sentences = [s for _, _, s in sorted(chosen, key=lambda t: t[1])]
    return {"sentences": sentences, "keywords": keywords(text)}
