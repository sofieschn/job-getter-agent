from __future__ import annotations

import re

SECTION_HEADERS = {
    "erfarenhet",
    "experience",
    "education",
    "utbildning",
    "skills",
    "fardigheter",
    "färdigheter",
    "about",
    "om",
}

DATE_HINTS = (
    "present",
    "nuvarande",
    "jan",
    "feb",
    "mar",
    "apr",
    "maj",
    "jun",
    "jul",
    "aug",
    "sep",
    "okt",
    "nov",
    "dec",
    "månad",
    "år",
)


def _clean_lines(raw_profile: str) -> list[str]:
    lines = [ln.strip() for ln in raw_profile.splitlines() if ln.strip()]
    cleaned: list[str] = []
    for ln in lines:
        low = ln.lower().strip(":")
        if low in SECTION_HEADERS:
            continue
        cleaned.append(ln)
    return cleaned


def _looks_like_date_or_duration(text: str) -> bool:
    low = text.lower()
    if any(tok in low for tok in DATE_HINTS):
        return True
    return bool(re.search(r"\b\d{4}\b", low))


def _looks_like_location(text: str) -> bool:
    low = text.lower()
    if any(tok in low for tok in ("kommun", "län", "sverige", "sweden", "stockholm")):
        return True
    if "," in text and len(text.split()) >= 2:
        return True
    return False


def _valid_info_line(text: str) -> bool:
    low = text.lower()
    return low not in SECTION_HEADERS and not _looks_like_date_or_duration(text)


def normalize_profile(raw_profile: str) -> str:
    """Convert noisy LinkedIn-like plaintext profile into a compact structured summary."""
    lines = _clean_lines(raw_profile)
    if not lines:
        return ""

    name = lines[0]
    headline = lines[1] if len(lines) > 1 else ""
    location = ""
    idx = 2
    if len(lines) > 2 and _looks_like_location(lines[2]):
        location = lines[2]
        idx = 3

    body = lines[idx:]
    experiences: list[dict[str, str]] = []
    used_indices: set[int] = set()

    # LinkedIn plaintext often places dates between role metadata and location/detail lines.
    for i, ln in enumerate(body):
        if not _looks_like_date_or_duration(ln):
            continue

        date_line = ln
        company = ""
        title = ""
        location_line = ""
        details: list[str] = []

        if i - 2 >= 0 and _valid_info_line(body[i - 2]) and not _looks_like_location(body[i - 2]):
            company = body[i - 2]
            used_indices.add(i - 2)
        if i - 1 >= 0 and _valid_info_line(body[i - 1]) and not _looks_like_location(body[i - 1]):
            title = body[i - 1]
            used_indices.add(i - 1)

        j = i + 1
        while j < len(body) and not _looks_like_date_or_duration(body[j]):
            candidate = body[j]
            if _looks_like_location(candidate) and not location_line:
                location_line = candidate
            elif _valid_info_line(candidate):
                details.append(candidate)
            used_indices.add(j)
            j += 1

        experiences.append(
            {
                "company": company,
                "title": title,
                "date": date_line,
                "location": location_line,
                "details": " | ".join(details[:2]),
            }
        )
        used_indices.add(i)

    out: list[str] = []
    out.append(f"Name: {name}")
    if headline:
        out.append(f"Headline: {headline}")
    if location:
        out.append(f"Location: {location}")

    if experiences:
        out.append("Experience records:")
        for exp in experiences[:10]:
            parts: list[str] = []
            if exp["company"]:
                parts.append(f"Company: {exp['company']}")
            if exp["title"]:
                parts.append(f"Role: {exp['title']}")
            parts.append(f"Date: {exp['date']}")
            if exp["location"]:
                parts.append(f"Location: {exp['location']}")
            if exp["details"]:
                parts.append(f"Details: {exp['details']}")
            out.append("- " + "; ".join(parts))

    leftovers = [
        body[i]
        for i in range(len(body))
        if i not in used_indices and _valid_info_line(body[i]) and not _looks_like_location(body[i])
    ]
    if leftovers:
        out.append("Other profile lines:")
        for item in leftovers[:8]:
            out.append(f"- {item}")

    return "\n".join(out)
