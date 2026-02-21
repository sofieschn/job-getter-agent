from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .llm import LLMClient
from .mcp_tools import get_tool_provider
from .tools.profile_parser import normalize_profile


@dataclass
class AgentConfig:
    job_path: str
    profile_path: str
    company: str
    role: str
    tone: str = "professional"
    max_words: int = 320
    threshold: int = 80
    max_iters: int = 4
    use_mcp: bool = False


SYSTEM_PROMPT = (
    "You are a careful job application writing assistant. "
    "Return markdown only, no code fences. "
    "Never invent metrics, project names, roles, dates, or achievements. "
    "Write in a warm, human voice: personal but concise, and specific to the target job."
)

NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?%?\b")
MOTIVATION_MARKERS = (
    "motivated",
    "drawn to",
    "excited",
    "because",
    "why",
    "care about",
    "interested in",
)
SKILL_TERMS = (
    "python",
    "sql",
    "javascript",
    "typescript",
    "machine learning",
    "analytics",
    "leadership",
    "stakeholder",
    "communication",
    "api",
    "cloud",
)


def _unsupported_numbers(letter: str, allowed_source_text: str) -> list[str]:
    allowed = set(NUMBER_RE.findall(allowed_source_text))
    used = NUMBER_RE.findall(letter)
    return sorted({n for n in used if n not in allowed})


def _motivation_todos(letter: str, company: str, role: str) -> list[str]:
    todos: list[str] = []
    low = letter.lower()

    if company.lower() not in low:
        todos.append(f"Add a clear 'why {company}' motivation sentence tied to the company context.")
    if role.lower() not in low:
        todos.append(f"Name the exact role ({role}) and why it fits your goals.")

    if not any(marker in low for marker in MOTIVATION_MARKERS):
        todos.append("Add personal motivation language (why this role/company matters to you).")

    skill_hits = sum(low.count(term) for term in SKILL_TERMS)
    if skill_hits > 8:
        todos.append("Reduce skill-list style phrasing and focus more on motivation and concrete fit.")

    return todos


def _initial_prompt(
    job_ad: str,
    normalized_profile: str,
    raw_profile: str,
    keywords: list[str],
    company: str,
    role: str,
    tone: str,
    max_words: int,
) -> str:
    return f"""
Draft a cover letter in markdown.

Constraints:
- Company: {company}
- Role: {role}
- Tone: {tone}
- Max words: {max_words}
- Include role-relevant evidence from the profile.
- Reflect these keywords naturally where accurate: {', '.join(keywords)}
- Include: greeting, intro, fit paragraph (or bullets), and closing.
- Do not invent any numbers or outcomes. Use only numbers already present in the profile source text.
- If no metric is available, use qualitative phrasing instead of guessing.
- Prioritize motivation for this specific company and role, not a generic skills summary.
- Include one short, explicit 'why this company/role' paragraph.
- Keep the voice natural and personal, not overly formal or stiff.

Job ad:
{job_ad}

Candidate profile (normalized summary):
{normalized_profile}

Candidate profile (raw source text):
{raw_profile}
""".strip()


def _revision_prompt(
    previous_letter: str,
    score_report: dict[str, Any],
    company: str,
    role: str,
    tone: str,
    max_words: int,
    unsupported_numbers: list[str] | None = None,
) -> str:
    todos = score_report.get("todo_list", [])
    if unsupported_numbers:
        todos = todos + [
            "Remove unsupported numeric claims: "
            + ", ".join(unsupported_numbers)
            + ". Keep only numbers present in profile source text."
        ]
    todos_md = "\n".join(f"- {x}" for x in todos)
    return f"""
Revise the markdown cover letter below.

Target:
- Company: {company}
- Role: {role}
- Tone: {tone}
- Max words: {max_words}
- Do not invent metrics or numbers. Keep only profile-supported facts.
- Make the letter sound personal and motivated for this exact job/company.
- Do not over-index on listing skills; focus on motivation + relevant evidence.

Deterministic score report:
- Overall: {score_report.get('overall_score')}
- Subscores: {score_report.get('subscores')}
- To-do:
{todos_md}

Return only the improved markdown letter.

Current letter:
{previous_letter}
""".strip()


def run_agent(config: AgentConfig) -> dict[str, Any]:
    tools = get_tool_provider(config.use_mcp)
    llm = LLMClient()

    job_ad = tools.load_text_file(config.job_path)
    profile = tools.load_text_file(config.profile_path)
    normalized_profile = normalize_profile(profile)

    keywords = tools.extract_keywords(job_ad, top_n=12)

    state: dict[str, Any] = {
        "goal": f"Create a high-quality cover letter for {config.role} at {config.company}",
        "constraints": {
            "tone": config.tone,
            "max_words": config.max_words,
            "threshold": config.threshold,
            "max_iters": config.max_iters,
            "use_mcp": config.use_mcp,
        },
        "iterations": [],
        "score_history": [],
        "latest_letter": "",
    }

    Path(".agent").mkdir(exist_ok=True)
    Path("out").mkdir(exist_ok=True)

    current_letter = llm.complete(
        _initial_prompt(
            job_ad=job_ad,
            normalized_profile=normalized_profile,
            raw_profile=profile,
            keywords=keywords,
            company=config.company,
            role=config.role,
            tone=config.tone,
            max_words=config.max_words,
        ),
        system_prompt=SYSTEM_PROMPT,
    )

    previous_score = -1
    stop_reason = "max_iters_reached"

    for i in range(1, config.max_iters + 1):
        report = tools.score_letter(
            letter=current_letter,
            keywords=keywords,
            min_words=max(120, config.max_words - 140),
            max_words=config.max_words,
        )
        unsupported_numbers = _unsupported_numbers(current_letter, profile)
        motivation_todos = _motivation_todos(current_letter, config.company, config.role)
        if unsupported_numbers:
            report["unsupported_numbers"] = unsupported_numbers
            report["todo_list"] = report.get("todo_list", []) + [
                "Remove unsupported numeric claims: "
                + ", ".join(unsupported_numbers)
                + ". Only keep numbers directly present in the profile source text."
            ]
            report["overall_score"] = max(0, int(report["overall_score"]) - min(30, 10 * len(unsupported_numbers)))
        if motivation_todos:
            report["todo_list"] = report.get("todo_list", []) + motivation_todos
            report["motivation_checks"] = {
                "company_mentioned": config.company.lower() in current_letter.lower(),
                "role_mentioned": config.role.lower() in current_letter.lower(),
                "motivation_language": any(m in current_letter.lower() for m in MOTIVATION_MARKERS),
            }
            report["overall_score"] = max(0, int(report["overall_score"]) - min(20, 5 * len(motivation_todos)))

        score = int(report["overall_score"])
        state["iterations"].append(
            {
                "iteration": i,
                "score": score,
                "report": report,
                "letter": current_letter,
            }
        )
        state["score_history"].append(score)
        state["latest_letter"] = current_letter

        tools.save_output_json(".agent/state.json", state)

        if score >= config.threshold:
            stop_reason = "threshold_reached"
            break

        if i < config.max_iters and score <= previous_score:
            stop_reason = "no_improvement"
            break

        previous_score = score

        if i < config.max_iters:
            current_letter = llm.complete(
                _revision_prompt(
                    previous_letter=current_letter,
                    score_report=report,
                    company=config.company,
                    role=config.role,
                    tone=config.tone,
                    max_words=config.max_words,
                    unsupported_numbers=unsupported_numbers,
                ),
                system_prompt=SYSTEM_PROMPT,
            )

    final_letter = state["latest_letter"]
    final_score = state["score_history"][-1] if state["score_history"] else 0

    tools.save_output("out/cover_letter.md", final_letter)
    tools.save_output_json(
        "out/report.json",
        {
            "config": {
                "job": config.job_path,
                "profile": config.profile_path,
                "company": config.company,
                "role": config.role,
                "tone": config.tone,
                "max_words": config.max_words,
                "threshold": config.threshold,
                "max_iters": config.max_iters,
                "use_mcp": config.use_mcp,
            },
            "keywords": keywords,
            "normalized_profile": normalized_profile,
            "stop_reason": stop_reason,
            "final_score": final_score,
            "iterations": state["iterations"],
            "latest_letter": final_letter,
        },
    )

    return {
        "stop_reason": stop_reason,
        "final_score": final_score,
        "iterations": len(state["iterations"]),
        "state_path": ".agent/state.json",
        "letter_path": "out/cover_letter.md",
        "report_path": "out/report.json",
    }
