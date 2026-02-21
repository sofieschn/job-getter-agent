from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from openai import OpenAI


class LLMClient:
    """Thin OpenAI wrapper that returns plain text."""

    def __init__(self, model: Optional[str] = None) -> None:
        self.model = model or os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
        self._client: Optional[OpenAI] = None

    @staticmethod
    def _load_dotenv_if_present() -> None:
        # Lightweight .env loader to avoid extra runtime dependency.
        candidates = [Path.cwd() / ".env", Path.cwd().parent / ".env"]
        for env_path in candidates:
            if not env_path.exists():
                continue
            for raw_line in env_path.read_text(encoding="utf-8").splitlines():
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if line.startswith("export "):
                    line = line[len("export ") :].strip()
                if "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip("'\"")
                if key and key not in os.environ:
                    os.environ[key] = value

    def _get_client(self) -> OpenAI:
        if self._client is not None:
            return self._client
        self._load_dotenv_if_present()
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Put it in your shell env or in .env "
                "(either ./job-app-agent/.env or ../.env)."
            )
        self._client = OpenAI(api_key=api_key)
        return self._client

    def complete(self, prompt: str, system_prompt: str = "") -> str:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = self._get_client().chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=0.2,
        )
        content = response.choices[0].message.content or ""
        return content.strip()
