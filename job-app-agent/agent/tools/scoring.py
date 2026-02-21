from __future__ import annotations

import re
from collections import Counter
from typing import Any

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "he",
    "in", "is", "it", "its", "of", "on", "that", "the", "to", "was", "were", "will",
    "with", "we", "you", "your", "our", "or", "this", "their", "they", "them", "i",
    "my", "me", "us", "but", "if", "into", "about", "than", "then", "so", "can",
    "have", "had", "having", "not", "no", "yes", "all", "any", "each", "more", "most",
    "other", "such", "only", "own", "same", "too", "very", "job", "role", "team",
    "company", "experience", "work", "working", "skills", "skill", "position",
}

WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9\-']+")
TECH_TERMS = {
    "python",
    "sql",
    "javascript",
    "typescript",
    "java",
    "go",
    "rust",
    "aws",
    "gcp",
    "azure",
    "docker",
    "kubernetes",
    "api",
    "ml",
    "ai",
    "analytics",
    "pipeline",
    "pipelines",
}


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in WORD_RE.findall(text)]


def extract_keywords(text: str, top_n: int = 12) -> list[str]:
    tokens = [t for t in _tokenize(text) if t not in STOPWORDS and len(t) > 2]
    counts = Counter(tokens)
    ranked = sorted(counts.items(), key=lambda x: (-x[1], -(x[0] in TECH_TERMS), x[0]))
    return [w for w, _ in ranked[:top_n]]


def _word_count(text: str) -> int:
    return len(_tokenize(text))


def _keyword_coverage(text: str, keywords: list[str]) -> tuple[int, list[str], list[str]]:
    text_l = text.lower()
    found = [k for k in keywords if re.search(rf"\b{re.escape(k.lower())}\b", text_l)]
    missing = [k for k in keywords if k not in found]
    if not keywords:
        return 100, found, missing
    pct = int(round((len(found) / len(keywords)) * 100))
    return pct, found, missing


def _evidence_signals(text: str) -> tuple[int, dict[str, int]]:
    metrics = re.findall(r"\b\d+(?:\.\d+)?%?\b", text)
    named_items = re.findall(
        r"\b(?:Project|Program|Initiative|Platform|Team|Product|Internship|Role|Campaign)\s+[A-Z][A-Za-z0-9_-]*",
        text,
    )
    title_line_hits = re.findall(
        r"\b(?:Engineer|Analyst|Scientist|Manager|Lead|Developer|Consultant|Designer|Researcher)\b",
        text,
    )

    evidence_count = len(metrics) + len(named_items) + min(len(title_line_hits), 3)
    # 0..100 scaled: full points around >=7 signals
    score = min(100, int((evidence_count / 7) * 100))
    detail = {
        "metrics": len(metrics),
        "named_items": len(named_items),
        "role_terms": len(title_line_hits),
    }
    return score, detail


def _structure_checks(text: str) -> tuple[int, dict[str, bool]]:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    top = "\n".join(lines[:5]).lower()
    low = text.lower()

    greeting = bool(re.search(r"\b(dear|hello|hiring manager|recruiting team)\b", top))
    intro = bool(re.search(r"\b(apply|applying|excited|interest|interested|writing to)\b", low))
    fit = bool(re.search(r"\b(i bring|my background|my experience|i have led|i have built|fit)\b", low)) or ("- " in text)
    closing = bool(re.search(r"\b(sincerely|best regards|thank you|thanks for your consideration)\b", low))

    checks = {
        "greeting": greeting,
        "intro": intro,
        "fit": fit,
        "closing": closing,
    }
    score = int((sum(checks.values()) / 4) * 100)
    return score, checks


def _repetition_penalty(text: str) -> tuple[int, list[str]]:
    tokens = _tokenize(text)
    if len(tokens) < 10:
        return 0, []

    ngrams = [" ".join(tokens[i : i + 3]) for i in range(len(tokens) - 2)]
    counts = Counter(ngrams)
    repeated = [ng for ng, c in counts.items() if c > 1 and len(set(ng.split())) > 1]
    penalty = min(15, len(repeated) * 2)
    return penalty, repeated[:8]


def score_letter(
    letter: str,
    keywords: list[str],
    min_words: int = 180,
    max_words: int = 320,
) -> dict[str, Any]:
    wc = _word_count(letter)
    if min_words <= wc <= max_words:
        wc_score = 100
    else:
        dist = min(abs(wc - min_words), abs(wc - max_words))
        wc_score = max(0, 100 - min(100, dist * 2))

    kw_score, found_keywords, missing_keywords = _keyword_coverage(letter, keywords)
    evidence_score, evidence_detail = _evidence_signals(letter)
    structure_score, structure_checks = _structure_checks(letter)
    repetition_penalty, repeated_phrases = _repetition_penalty(letter)

    total = (
        0.2 * wc_score
        + 0.35 * kw_score
        + 0.2 * evidence_score
        + 0.25 * structure_score
        - repetition_penalty
    )
    overall = max(0, min(100, int(round(total))))

    todo_list: list[str] = []
    if wc_score < 80:
        todo_list.append(f"Adjust length to {min_words}-{max_words} words (current: {wc}).")
    if kw_score < 70 and missing_keywords:
        todo_list.append("Increase keyword alignment: " + ", ".join(missing_keywords[:8]) + ".")
    if evidence_score < 65:
        todo_list.append("Add concrete evidence: metrics, outcomes, and named projects/roles.")
    if structure_score < 100:
        missing_sections = [k for k, v in structure_checks.items() if not v]
        todo_list.append("Fix letter structure by adding: " + ", ".join(missing_sections) + ".")
    if repetition_penalty > 0:
        todo_list.append("Reduce repeated phrases and vary wording.")

    if not todo_list and overall < 100:
        todo_list.append("Improve clarity and specificity in at least one paragraph.")

    return {
        "overall_score": overall,
        "subscores": {
            "word_count": wc_score,
            "keyword_coverage": kw_score,
            "evidence_density": evidence_score,
            "structure": structure_score,
            "repetition_penalty": repetition_penalty,
        },
        "word_count": wc,
        "constraints": {"min_words": min_words, "max_words": max_words},
        "keywords": {
            "target": keywords,
            "found": found_keywords,
            "missing": missing_keywords,
        },
        "evidence_detail": evidence_detail,
        "structure_checks": structure_checks,
        "repeated_phrases": repeated_phrases,
        "todo_list": todo_list,
    }
