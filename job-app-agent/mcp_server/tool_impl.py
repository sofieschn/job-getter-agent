from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agent.tools.scoring import extract_keywords as extract_keywords_local
from agent.tools.scoring import score_letter as score_letter_local


def load_text_file(path: str) -> str:
    return Path(path).read_text(encoding="utf-8")


def extract_keywords(text: str, top_n: int = 12) -> list[str]:
    return extract_keywords_local(text=text, top_n=top_n)


def score_letter(letter: str, keywords: list[str], min_words: int = 180, max_words: int = 320) -> dict[str, Any]:
    return score_letter_local(letter=letter, keywords=keywords, min_words=min_words, max_words=max_words)


def save_output(path: str, content: str) -> str:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return str(p)


def save_output_json(path: str, payload: dict[str, Any]) -> str:
    return save_output(path, json.dumps(payload, indent=2, ensure_ascii=False))
