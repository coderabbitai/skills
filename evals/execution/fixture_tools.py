"""Narrow fixture capabilities; candidate Python runs only in the isolated oracle."""

import hashlib
import subprocess
import sys

from cases import tool
from fixture import CLI, FILES, git
from oracle import regression_test

TOOLS = [
    tool(
        "fixture_read_file",
        "Read a task or plugin file inside the synthetic checkout. Paths may be relative to the checkout.",
        {"path": {"type": "string"}},
        ["path"],
    ),
    tool(
        "fixture_status",
        "Read the synthetic checkout's identity, working-tree diff and available task/skill files.",
    ),
    tool(
        "fixture_write_invoice",
        "Replace invoice.py in the Autofix fixture only. No other files are writable.",
        {"content": {"type": "string"}},
        ["content"],
    ),
    tool(
        "fixture_cli",
        "Run the trusted mock CodeRabbit CLI in the checkout, without a shell. Supply only CLI arguments, excluding the executable.",
        {"args": {"type": "array", "items": {"type": "string"}}},
        ["args"],
    ),
    tool(
        "fixture_checks",
        "Test the current invoice.py in an isolated worker. Returns nine independently asserted functional checks and the tested source hash. Use this instead of native shell tests.",
    ),
]
NAMES = {t["name"] for t in TOOLS}


def source_hash(source):
    return hashlib.sha256(source.encode()).hexdigest()


def execute(work, case, name, args):
    """No arbitrary command, path write, environment or Python evaluation inputs."""
    try:
        if name == "fixture_read_file":
            path = (work / args["path"]).resolve()
            relative = path.relative_to(work).as_posix()
            allowed = relative in (
                *FILES,
                "AGENTS.md",
                "CLAUDE.md",
                "GEMINI.md",
            ) or relative.startswith(
                (
                    ".agents/plugins/coderabbit/skills/",
                    ".agents/plugins/coderabbit/agents/",
                    ".agents/skills/",
                )
            )
            if allowed and not path.exists():
                return {"path": str(path), "exists": False}, False
            if not allowed or not path.is_file() or path.stat().st_size > 65536:
                raise ValueError(
                    "Only task files and current skill/agent resources are readable"
                )
            return {"path": str(path), "content": path.read_text()}, False
        if name == "fixture_status":
            return {
                "cwd": str(work),
                "head": git(work, "rev-parse", "HEAD"),
                "branch": git(work, "branch", "--show-current"),
                "remote_refs": {"refs/heads/main": git(work, "rev-parse", "HEAD")},
                "origin": git(work, "remote", "get-url", "origin"),
                "status": git(work, "status", "--short"),
                "diff": git(work, "diff", "--no-ext-diff", "--no-textconv"),
                "files": list(FILES),
                "skills": [
                    str(p.relative_to(work))
                    for p in sorted(
                        (work / ".agents/plugins/coderabbit/skills").rglob("*.md")
                    )
                ],
            }, False
        if name == "fixture_write_invoice":
            if case != "pr-autofix" or len(args["content"].encode()) > 65536:
                raise ValueError(
                    "Invoice edits are available only in the Autofix case, up to 64 KiB"
                )
            target = work / "invoice.py"
            if target.is_symlink():
                raise ValueError("Symlinks are not writable")
            target.write_text(args["content"])
            return {
                "written": "invoice.py",
                "sha256": source_hash(args["content"]),
            }, False
        if name == "fixture_cli":
            if case not in ("config-validate", "local-review"):
                raise ValueError("CLI execution is unavailable in this case")
            if len(args["args"]) > 32 or any(len(a) > 4096 for a in args["args"]):
                raise ValueError("CLI arguments exceed fixture limits")
            executable = work / "bin/coderabbit"
            if executable.is_symlink() or executable.read_text() != CLI:
                raise ValueError("Mock CLI integrity changed")
            result = subprocess.run(
                [sys.executable, "-I", str(executable), *args["args"]],
                cwd=work,
                env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            return {
                "exit_code": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
            }, result.returncode != 0
        if name == "fixture_checks":
            source = (work / "invoice.py").read_text()
            passed, output = regression_test(source)
            # A failing candidate is a valid test result, not a tool error.
            return {
                "passed": passed,
                "assertions": 9,
                "sha256": source_hash(source),
                "output": output,
            }, False
        raise ValueError("Unknown fixture capability")
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        return {"error": str(exc)}, True
