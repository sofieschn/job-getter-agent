from agent.tools.scoring import extract_keywords, score_letter


def test_extract_keywords_prefers_frequent_non_stopwords() -> None:
    text = (
        "Python data pipelines with Python and SQL. "
        "Build analytics pipelines and machine learning workflows."
    )
    kws = extract_keywords(text, top_n=5)
    assert "python" in kws
    assert "pipelines" in kws
    assert "sql" in kws


def test_score_letter_returns_expected_shape() -> None:
    letter = """Dear Hiring Manager,\n
I am excited to apply for the Data Analyst role. I improved dashboard adoption by 32% and reduced reporting latency by 40% in Project Atlas.
My background includes Python, SQL, and experimentation, and I have led cross-functional analytics initiatives.
Thank you for your consideration.\n
Sincerely,\nCandidate
"""
    report = score_letter(
        letter=letter,
        keywords=["python", "sql", "analytics", "experimentation"],
        min_words=40,
        max_words=220,
    )

    assert isinstance(report["overall_score"], int)
    assert 0 <= report["overall_score"] <= 100
    assert "todo_list" in report
    assert "subscores" in report
    assert report["structure_checks"]["greeting"] is True
    assert report["structure_checks"]["closing"] is True
