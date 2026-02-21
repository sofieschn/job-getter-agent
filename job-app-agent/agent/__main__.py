from __future__ import annotations

import argparse
import json

from .loop import AgentConfig, run_agent


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent")
    sub = parser.add_subparsers(dest="command", required=True)

    run_cmd = sub.add_parser("run", help="Run cover letter agent loop")
    run_cmd.add_argument("--job", required=True, help="Path to job ad file")
    run_cmd.add_argument("--profile", required=True, help="Path to profile file")
    run_cmd.add_argument("--company", required=True, help="Company name")
    run_cmd.add_argument("--role", required=True, help="Role title")
    run_cmd.add_argument("--tone", default="professional", help="Writing tone")
    run_cmd.add_argument("--max-words", type=int, default=320, help="Maximum words")
    run_cmd.add_argument("--threshold", type=int, default=80, help="Score threshold")
    run_cmd.add_argument("--max-iters", type=int, default=4, help="Max number of iterations")
    run_cmd.add_argument("--mcp", action="store_true", help="Use MCP tool provider")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.command == "run":
        config = AgentConfig(
            job_path=args.job,
            profile_path=args.profile,
            company=args.company,
            role=args.role,
            tone=args.tone,
            max_words=args.max_words,
            threshold=args.threshold,
            max_iters=args.max_iters,
            use_mcp=args.mcp,
        )
        result = run_agent(config)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
