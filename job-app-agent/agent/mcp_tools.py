from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol

from agent.tools.scoring import extract_keywords, score_letter


class ToolProvider(Protocol):
    def load_text_file(self, path: str) -> str: ...

    def extract_keywords(self, text: str, top_n: int = 12) -> list[str]: ...

    def score_letter(
        self, letter: str, keywords: list[str], min_words: int = 180, max_words: int = 320
    ) -> dict[str, Any]: ...

    def save_output(self, path: str, content: str) -> str: ...

    def save_output_json(self, path: str, payload: dict[str, Any]) -> str: ...


class LocalToolProvider:
    def load_text_file(self, path: str) -> str:
        return Path(path).read_text(encoding="utf-8")

    def extract_keywords(self, text: str, top_n: int = 12) -> list[str]:
        return extract_keywords(text, top_n=top_n)

    def score_letter(
        self, letter: str, keywords: list[str], min_words: int = 180, max_words: int = 320
    ) -> dict[str, Any]:
        return score_letter(letter=letter, keywords=keywords, min_words=min_words, max_words=max_words)

    def save_output(self, path: str, content: str) -> str:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return str(p)

    def save_output_json(self, path: str, payload: dict[str, Any]) -> str:
        return self.save_output(path, json.dumps(payload, indent=2, ensure_ascii=False))


class MCPToolProvider:
    """Proxy that routes operations through MCP tool implementations."""

    def __init__(self) -> None:
        from mcp_server import tool_impl

        self._tool_impl = tool_impl

    def load_text_file(self, path: str) -> str:
        return self._tool_impl.load_text_file(path)

    def extract_keywords(self, text: str, top_n: int = 12) -> list[str]:
        return self._tool_impl.extract_keywords(text, top_n=top_n)

    def score_letter(
        self, letter: str, keywords: list[str], min_words: int = 180, max_words: int = 320
    ) -> dict[str, Any]:
        return self._tool_impl.score_letter(letter=letter, keywords=keywords, min_words=min_words, max_words=max_words)

    def save_output(self, path: str, content: str) -> str:
        return self._tool_impl.save_output(path, content)

    def save_output_json(self, path: str, payload: dict[str, Any]) -> str:
        return self._tool_impl.save_output_json(path, payload)



def get_tool_provider(use_mcp: bool) -> ToolProvider:
    if use_mcp:
        return MCPToolProvider()
    return LocalToolProvider()
