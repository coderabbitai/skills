#!/usr/bin/env python3
"""Regrade retained executions and require a complete cross-host matrix."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from cases import CASES, DELEGATE_CASES
from run import dump, grade


def report(inputs, hosts, delegate=False):
    selected = {}
    for root in inputs:
        for host in hosts:
            for folder in (root / host).glob("*"):
                if folder.is_dir() and folder.name in CASES:
                    # Explicit input order chooses the corrected attempt, including failures.
                    selected[host, folder.name] = folder / "result.json"
    results = []
    for host in hosts:
        for name in DELEGATE_CASES if delegate else CASES:
            path = selected.get((host, name))
            if path is None:
                result = {"passed": False, "failed": ["missing_execution"]}
            else:
                try:
                    previous = json.loads(path.read_text())
                    if not isinstance(previous, dict):
                        raise ValueError("result.json must contain a JSON object")
                    if "returncode" not in previous:
                        result = {
                            "passed": False,
                            "failed": ["blocked_execution"],
                            "detail": previous.get("blocked"),
                        }
                    else:
                        metadata = json.loads(
                            (path.parent / "metadata.json").read_text()
                        )
                        if not isinstance(metadata, dict):
                            raise ValueError("metadata.json must contain a JSON object")
                        if (metadata.get("execution_mode") == "delegate") != delegate:
                            raise ValueError(
                                "Evidence execution mode does not match the requested matrix"
                            )
                        result = grade(
                            name,
                            path.parent,
                            previous["returncode"],
                            previous["timed_out"],
                        )
                except (
                    AttributeError,
                    OSError,
                    ValueError,
                    KeyError,
                    TypeError,
                    RuntimeError,
                    subprocess.SubprocessError,
                ) as exc:
                    result = {
                        "passed": False,
                        "failed": ["invalid_evidence"],
                        "detail": str(exc),
                    }
                result["evidence"] = str(path.parent)
            results.append(dict(result, host=host, case=name))
    return {"passed": all(r["passed"] for r in results), "results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, action="append", required=True)
    parser.add_argument(
        "--host", choices=("claude", "codex", "antigravity"), action="append"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--delegate", action="store_true")
    args = parser.parse_args()
    if args.delegate and "codex" in (args.host or []):
        parser.error("Codex does not register the packaged Markdown delegates")
    result = report(
        [p.resolve() for p in args.input],
        args.host
        or (
            ["claude", "antigravity"]
            if args.delegate
            else ["claude", "codex", "antigravity"]
        ),
        delegate=args.delegate,
    )
    dump(args.output, result)
    for row in result["results"]:
        print(
            row["host"],
            row["case"],
            "PASS" if row["passed"] else "FAIL: " + ", ".join(row["failed"]),
        )
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
