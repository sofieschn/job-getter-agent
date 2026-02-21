# job-app-agent

A Python CLI agent that drafts and iteratively improves cover letters against a deterministic scoring function.

## CLI

```bash
python -m agent run \
  --job path/to/job.txt \
  --profile path/to/profile.txt \
  --company "Acme" \
  --role "Data Scientist" \
  --tone professional \
  --max-words 320 \
  --threshold 80 \
  --max-iters 4
```

Add `--mcp` to route keyword extraction, scoring, file loading, and output saving through MCP tool implementations.

## Outputs

- `.agent/state.json`
- `out/cover_letter.md`
- `out/report.json`

## Environment

Set `OPENAI_API_KEY`.
Optional: `OPENAI_MODEL` (default: `gpt-4.1-mini`).

## MCP server

A minimal MCP server is included at `mcp_server/server.py` with tools:
- `extract_keywords`
- `score_letter`
- `save_output`
- `load_text_file`

Run it with:

```bash
python -m mcp_server.server
```
