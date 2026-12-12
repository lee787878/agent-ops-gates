"""Command-line interface for agent-ops-gates."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from .checker import DEFAULT_INTERNAL_TERMS, check_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-ops-gates",
        description="Run deterministic pre-publication checks on reader-facing copy.",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        help="UTF-8 text files to check. Reads standard input when omitted or '-'.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="JSON config with internal_terms, disabled_rules, and check_emoji.",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text).",
    )
    parser.add_argument(
        "--check-emoji",
        action="store_true",
        help="Also reject emoji in the checked copy.",
    )
    return parser


def load_config(path: Path | None) -> dict[str, object]:
    if path is None:
        return {}
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("config root must be a JSON object")
    return data


def read_inputs(paths: Sequence[str]) -> list[tuple[str, str]]:
    if not paths:
        return [("<stdin>", sys.stdin.read())]

    inputs: list[tuple[str, str]] = []
    for raw_path in paths:
        if raw_path == "-":
            inputs.append(("<stdin>", sys.stdin.read()))
        else:
            path = Path(raw_path)
            inputs.append((str(path), path.read_text(encoding="utf-8")))
    return inputs


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
        inputs = read_inputs(args.paths)
    except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
        print(f"agent-ops-gates: {exc}", file=sys.stderr)
        return 2

    internal_terms = config.get("internal_terms", DEFAULT_INTERNAL_TERMS)
    disabled_rules = config.get("disabled_rules", ())
    check_emoji = bool(config.get("check_emoji", False) or args.check_emoji)

    if not isinstance(internal_terms, (list, tuple)) or not all(
        isinstance(term, str) for term in internal_terms
    ):
        print("agent-ops-gates: internal_terms must be a list of strings", file=sys.stderr)
        return 2
    if not isinstance(disabled_rules, (list, tuple)) or not all(
        isinstance(rule, str) for rule in disabled_rules
    ):
        print("agent-ops-gates: disabled_rules must be a list of strings", file=sys.stderr)
        return 2

    report: list[dict[str, object]] = []
    for source, text in inputs:
        findings = check_text(
            text,
            internal_terms=internal_terms,
            disabled_rules=disabled_rules,
            check_emoji=check_emoji,
        )
        report.append(
            {
                "source": source,
                "ok": not findings,
                "findings": [finding.to_dict() for finding in findings],
            }
        )

    if args.format == "json":
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for item in report:
            findings = item["findings"]
            assert isinstance(findings, list)
            if not findings:
                print(f"{item['source']}: OK")
            for finding in findings:
                assert isinstance(finding, dict)
                print(
                    f"{item['source']}:{finding['line']}:{finding['column']}: "
                    f"{finding['rule']}: {finding['message']} "
                    f"[{finding['match']}]"
                )

    return 0 if all(item["ok"] for item in report) else 1


if __name__ == "__main__":
    raise SystemExit(main())
