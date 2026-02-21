from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

from . import tool_impl

mcp = FastMCP("job-app-agent-tools")


@mcp.tool()
def load_text_file(path: str) -> str:
    return tool_impl.load_text_file(path)


@mcp.tool()
def extract_keywords(text: str, top_n: int = 12) -> str:
    return json.dumps(tool_impl.extract_keywords(text, top_n=top_n), ensure_ascii=False)


@mcp.tool()
def score_letter(letter: str, keywords_json: str, min_words: int = 180, max_words: int = 320) -> str:
    keywords = json.loads(keywords_json)
    report = tool_impl.score_letter(letter=letter, keywords=keywords, min_words=min_words, max_words=max_words)
    return json.dumps(report, ensure_ascii=False)


@mcp.tool()
def save_output(path: str, content: str) -> str:
    return tool_impl.save_output(path, content)


if __name__ == "__main__":
    mcp.run()
