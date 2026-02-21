from agent.tools.profile_parser import normalize_profile


def test_normalize_profile_linkedin_style_text() -> None:
    raw = """Sofie Schnitzer
M.Sc. Software Engineering of Distributed Systems at KTH
Stockholm, Stockholms län, Sverige
Erfarenhet
ASSA ABLOY Group
Master Thesis Intern
januari 2026 - Present (2 månader)
Stockholms kommun
Scalable AI with MCP
KTH AI Society
1 år 1 månad
Head of IT and Board Member
augusti 2025 - Present (7 månader)
Stockholms kommun
"""

    normalized = normalize_profile(raw)

    assert "Name: Sofie Schnitzer" in normalized
    assert "Headline: M.Sc. Software Engineering of Distributed Systems at KTH" in normalized
    assert "Location: Stockholm, Stockholms län, Sverige" in normalized
    assert "Experience records:" in normalized
    assert "Company: ASSA ABLOY Group" in normalized
    assert "Location: Stockholms kommun" in normalized
    assert "Company: Stockholms kommun" not in normalized
