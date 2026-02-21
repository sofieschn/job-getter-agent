from mcp_server.tool_impl import extract_keywords, score_letter


def test_mcp_tool_impl_roundtrip() -> None:
    job = "Build reliable data pipelines in Python and SQL for analytics reporting."
    kws = extract_keywords(job, top_n=4)
    report = score_letter(
        letter="Dear Hiring Manager, I am interested. Built Project Mercury with 25% latency gain. Thanks.",
        keywords=kws,
        min_words=10,
        max_words=120,
    )
    assert isinstance(kws, list)
    assert "overall_score" in report
