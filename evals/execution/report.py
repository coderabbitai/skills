#!/usr/bin/env python3
"""Regrade retained executions and require a complete cross-host matrix."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from cases import CASES
from run import dump, grade


def report(inputs, hosts):
    selected = {}
    for root in inputs:
        for host in hosts:
            for folder in (root / host).glob("*"):
                if folder.is_dir() and folder.name in CASES:
                    # Explicit input order chooses the corrected attempt, including failures.
                    selected[host, folder.name] = folder / "result.json"
    results = []
    for host in hosts:
        for name in CASES:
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
                        result = grade(
                            name,
                            path.parent,
                            previous["returncode"],
                            previous["timed_out"],
                        )
                except (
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
    args = parser.parse_args()
    result = report(
        [p.resolve() for p in args.input],
        args.host or ["claude", "codex", "antigravity"],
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
