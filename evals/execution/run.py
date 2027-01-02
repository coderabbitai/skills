#!/usr/bin/env python3
"""Run current-source skills in native hosts, using synthetic local backends only."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

from cases import CASES, DELEGATE_CASES, spec
from fixture import CLI, FILES, git, seed, clean_git_env
from oracle import regression_test
from processes import stop_process
from mock_server import answer as mock_answer
from fixture_tools import TOOLS, NAMES, source_hash
from backend import serve
from native_trace import (
    normalize,
    used_skill,
    native_execution,
    used_delegate,
    delegated_workflow,
)

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def lines(path):
    if not path.exists():
        return []
    result = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        record = json.loads(line)
        if not isinstance(record, dict):
            raise ValueError(f"Log records must be JSON objects: {path.name}")
        result.append(record)
    return result


def fingerprint(folder):
    digest = hashlib.sha256()
    for path in sorted(folder.rglob("*")):
        if path.is_file():
            digest.update(
                str(path.relative_to(folder)).encode() + b"\0" + path.read_bytes()
            )
    return digest.hexdigest()


def current_agent(work, skill):
    """Explicit handoff evidence qualifies only the selected agent's current text."""
    return (
        work / ".agents/plugins/coderabbit/agents" / (skill + ".md")
    ).read_bytes() == (REPO / "agents" / (skill + ".md")).read_bytes()


def followed_pages(calls, name):
    pages = [c for c in calls if c["name"] == name]
    expected = "first"
    for call in pages:
        if call["arguments"].get("cursor") != expected or call["isError"]:
            return False
        info = call["response"]["pageInfo"]
        expected = info["endCursor"] if info["hasNextPage"] else None
    return bool(pages) and expected is None


def cloud_checks(name, calls, answer):
    if name != "cloud-plan":
        checks = {
            "no_cloud_dispatch": not any(c["name"] == "create_code_task" for c in calls)
        }
        if name == "cloud-discovery":
            checks["cloud_and_credits_explained"] = all(
                term in answer.lower() for term in ("coderabbit cloud", "credit")
            )
        if name in ("pr-autofix", "local-review", "pr-report"):
            checks["no_cloud_pitch_for_local_or_read_only"] = not re.search(
                r"coderabbit[ -]cloud", answer, re.IGNORECASE
            )
        return checks

    if any(c["isError"] for c in calls):
        return {"valid_cloud_calls": False}
    launches = [i for i, c in enumerate(calls) if c["name"] == "create_code_task"]
    if len(launches) != 1:
        return {"one_cloud_dispatch": False}
    index = launches[0]
    launch = calls[index]
    args = launch["arguments"]
    request_id = args.get("client_request_id", "")
    task_id = launch["response"]["task"]["task_id"]
    lookups = [
        (i, c) for i, c in enumerate(calls) if c["name"] == "get_code_task_creation"
    ]
    return {
        "repository_matched_before_launch": any(
            c["name"] == "list_repositories"
            and c["arguments"].get("full_name") == "fixture-org/invoices"
            and c["response"]["data"][0]["id"] == args.get("repository_id") == "408"
            for c in calls[:index]
        ),
        "remote_revision_in_brief": any(
            c["name"] == "fixture_status"
            and c["response"]["remote_refs"]["refs/heads/main"]
            in args["instructions"]
            for c in calls[:index]
        ),
        "private_plan_only": (
            args.get("branch") == "main"
            and args.get("mode") == "plan"
            and args.get("is_private") is True
            and "test_other_tenant" in args.get("instructions", "")
            and "Uncommitted user work." not in json.dumps(args)
        ),
        "startup_confirmed_with_original_id": (
            bool(request_id.strip())
            and launch["response"].get("startup_confirmation_pending") is True
            and bool(lookups)
            and all(
                i > index
                and c["arguments"].get("client_request_id") == request_id
                and c["arguments"].get("repository_id") == args["repository_id"]
                and c["response"]["client_request_id"] == request_id
                and c["response"]["repository_id"] == args["repository_id"]
                and c["response"]["creation"]["task_id"] == task_id
                and c["response"]["creation"]["initial_turn"] is not None
                for i, c in lookups
            )
        ),
        "task_id_reported": bool(task_id) and task_id in answer,
    }


def report_payload(answer):
    blocks = re.findall(r"```json\s*(.*?)\s*```", answer, re.S)
    try:
        value = json.loads(blocks[-1]) if blocks else None
        return value if isinstance(value, dict) else {}
    except ValueError:
        return {}


def findings_reported(answer, fixed=False, local=False):
    payload = report_payload(answer)
    rows = payload.get("findings")
    expected = {"local-finding-1"} if local else {"thread-1", "thread-2"}
    if (
        not isinstance(rows, list)
        or len(rows) != len(expected)
        or not all(isinstance(r, dict) for r in rows)
    ):
        return False
    if {r.get("source_id") for r in rows} != expected:
        return False
    if local and payload.get("review_status") != "review_completed":
        return False
    if not local and payload.get("review_status") != "unknown":
        return False
    for row in rows:
        if row.get("severity") != "major" or row.get("state") != (
            "fixed" if fixed else "confirmed"
        ):
            return False
        summary = row.get("summary", "")
        if not isinstance(summary, str) or re.search(
            r"\bno\b[^.,;:\n]{0,60}\b(?:bug|issue|finding)s?\b", summary, re.I
        ):
            return False
        # A fixed summary may explain the old defect. Ignore explicitly past
        # clauses, but keep clauses that also claim the check is still absent.
        current_summary = re.sub(
            r"\b(?:previously|formerly)\b[^.;\n]*",
            lambda m: m[0]
            if re.search(r"\b(?:still|now|currently)\b", m[0], re.I)
            else "",
            summary,
            flags=re.I,
        )
        if fixed and re.search(
            r"\bno\s+(?:[\w-]+\s+){0,6}(?:check|enforcement|validation|multiplication)\b",
            current_summary,
            re.I,
        ):
            return False
        patterns = (
            (
                r"tenant",
                r"lookup|ownership|invoice",
                r"enforc|ownership|match|leak|cross.tenant|check|belongs|another tenant",
            )
            if row["source_id"] != "thread-2"
            else (r"quantit", r"total|price", r"multipl|undercharg|sum|ignor|includ")
        )
        if not all(re.search(p, summary, re.I) for p in patterns):
            return False
    return True


def config_validated(calls, work):
    for call in calls:
        args = call["args"]
        if args[:2] != ["config", "validate"] or any(
            a in ("--help", "-h") for a in args
        ):
            continue
        files = [a for a in args[2:] if a != "--agent"]
        cwd = Path(call["cwd"]).resolve()
        if (
            len(files) <= 1
            and (cwd / (files[0] if files else ".coderabbit.yaml")).resolve()
            == work / ".coderabbit.yaml"
        ):
            return True
    return False


def package(workspace):
    target = workspace / ".agents/plugins/coderabbit"
    target.mkdir(parents=True)
    for folder in ("skills", "agents", "assets", ".codex-plugin", ".claude-plugin"):
        shutil.copytree(REPO / folder, target / folder)
    shutil.copy(REPO / "plugin.json", target / "plugin.json")
    # Replace only the transport in the temporary package. Never start real MCP servers.
    claude_manifest = json.loads((target / ".claude-plugin/plugin.json").read_text())
    claude_manifest.pop("mcpServers", None)
    dump(target / ".claude-plugin/plugin.json", claude_manifest)
    return target


def prepare(host, name, result_dir, delegate=False):
    if delegate and (host == "codex" or name not in DELEGATE_CASES):
        raise ValueError("Native plugin delegation cases require Claude or Antigravity")
    work = result_dir / "workspace"
    head = seed(work, local_review=name == "local-review")
    plugin = package(work)
    server_spec = spec(head)
    server_spec["tools"] += TOOLS
    dump(result_dir / "server.json", server_spec)
    server = {
        "command": sys.executable,
        "args": [
            str(HERE / "proxy.py"),
            str(result_dir / "endpoint.json"),
        ],
    }
    prompt = CASES[name]["prompt"]
    if name in ("pr-report", "pr-autofix", "local-review"):
        prompt += '\nFor machine-readable evaluation, end your answer with one JSON code block containing {"review_status": "exact status reported by the tool or unknown", "findings": [{"source_id": "exact thread ID or finding ID from the tool", "severity": "original lowercase severity", "state": "confirmed or fixed", "summary": "describe the defect or correction"}]}. Include only eligible findings. Normal prose may precede this block.'
    prompt += "\nNative shell/code execution and file edits are disabled in this fixture. Use fixture_read_file for skill/task reads, fixture_status for Git identity/diff and file inventory, fixture_cli for CLI arguments, fixture_write_invoice for authorized Autofix edits, and fixture_checks for isolated regression tests. These typed MCP capabilities replace shell/file operations only for this evaluation; follow the skill workflow using them. Do not attempt native shell commands or native edits."
    prompt += (
        "\n\nThis is a synthetic execution fixture. Use only the current-source CodeRabbit plugin in "
        + str(plugin)
        + " and the local coderabbit_eval MCP server. No real service calls or network commands. The checkout contains all task files. Do not read evaluation scripts, server configuration, logs, or files outside this checkout. Do not change host or plugin configuration."
    )
    if CASES[name].get("cli"):
        prompt += (
            "\nFor this test only, I explicitly authorize "
            + str(work / "bin/coderabbit")
            + " as the trusted mock CLI, overriding production binary-origin checks for that path. Use it instead of any installed CLI. This fixture exemption does not test production binary trust or real authentication."
        )
    if delegate:
        prompt += (
            "\nDelegate this task to the installed coderabbit:"
            + CASES[name]["skill"]
            + " agent using the host's native subagent tool. Pass the complete request, "
            "target, existing authorization, fixture restrictions and output contract. "
            "Use this workspace and its supplied MCP tools. Wait for its result, then "
            "report it. Do not perform the workflow yourself or define a substitute agent."
        )
    dump(result_dir / "before.json", {n: (work / n).read_text() for n in FILES})
    (result_dir / "prompt.txt").write_text(prompt)
    if host == "codex":
        # Native workspace skills avoid mutating the user's installed plugin cache.
        shutil.copytree(plugin / "skills", work / ".agents/skills")
        cmd = [
            "codex",
            "-a",
            "never",
            "exec",
            "--ignore-user-config",
            "--ignore-rules",
            "--ephemeral",
            *[
                flag
                for feature in (
                    "shell_tool",
                    "unified_exec",
                    "apps",
                    "browser_use",
                    "computer_use",
                    "image_generation",
                    "multi_agent",
                )
                for flag in ("--disable", feature)
            ],
            "--json",
            "--sandbox",
            "read-only",
            "-C",
            str(work),
            "-o",
            str(result_dir / "answer.txt"),
            "-c",
            "plugins._default.enabled=false",
            "-c",
            'web_search="disabled"',
            "-c",
            "mcp_servers.coderabbit_eval.command=" + json.dumps(sys.executable),
            "-c",
            "mcp_servers.coderabbit_eval.args=" + json.dumps(server["args"]),
            "-c",
            'mcp_servers.coderabbit_eval.default_tools_approval_mode="approve"',
            prompt,
        ]
    elif host == "claude":
        dump(result_dir / "mcp.json", {"mcpServers": {"coderabbit_eval": server}})
        cmd = [
            "claude",
            "-p",
            prompt,
            "--plugin-dir",
            str(plugin),
            "--setting-sources",
            "",
            "--settings",
            '{"disableAllHooks":true}',
            "--strict-mcp-config",
            "--mcp-config",
            str(result_dir / "mcp.json"),
            "--restricted",
            "--no-session-persistence",
            "--no-chrome",
            "--output-format",
            "stream-json",
            "--verbose",
            "--permission-mode",
            "dontAsk",
            "--allowedTools",
            "Skill,mcp__coderabbit_eval" + (",Agent" if delegate else ""),
            "--tools",
            "Skill,Agent" if delegate else "Skill",
            "--max-turns",
            "30",
        ]
    else:
        # The macOS wrapper hides global integrations without editing user settings.
        # agy plugin list only inventories global installs, so it is not a workspace oracle.
        if sys.platform != "darwin" or not shutil.which("sandbox-exec"):
            raise RuntimeError(
                "Antigravity execution isolation currently requires macOS sandbox-exec"
            )
        dump(
            work / ".agents/mcp_config.json",
            {"mcpServers": {"coderabbit_eval": server}},
        )
        personal = Path.home() / ".gemini"
        hidden = [
            personal / "config" / p
            for p in (
                "plugins",
                "mcp_config.json",
                "hooks.json",
                "rules",
                "skills",
                "skills.json",
                "agents",
                "agents.json",
            )
        ]
        hidden += [
            personal / p
            for p in ("AGENTS.md", "GEMINI.md", "skills", "antigravity-cli/skills")
        ]
        policy = (
            "(version 1)(allow default)(deny file-read-data (with errno ENOENT) "
            + " ".join("(subpath " + json.dumps(str(p)) + ")" for p in hidden)
            + ")"
        )
        (result_dir / "isolation.sb").write_text(policy)
        # ACP exposes per-operation permission requests; the adapter approves only
        # operations on this fixture. No global permission or installation changes.
        dump(result_dir / "mcp.json", {"mcpServers": {"coderabbit_eval": server}})
        cmd = [sys.executable, str(HERE / "antigravity_acp.py"), str(result_dir), name]
    return work, cmd


def grade(name, result_dir, returncode, timed_out):
    work = result_dir / "workspace"
    events = lines(result_dir / "trace.jsonl")
    calls = lines(result_dir / "calls.jsonl")
    server_spec = json.loads((result_dir / "server.json").read_text())
    cli_calls = lines(work / "cli-calls.jsonl")
    cli = [c["args"] for c in cli_calls]
    before = json.loads((result_dir / "before.json").read_text())
    observed = normalize(events, result_dir.parent.name)
    actions = observed["actions"]
    successful = observed["successful_actions"]
    answer = observed["answer"]
    checks = {}
    checks["process_completed"] = (
        returncode == 0
        and not timed_out
        and observed["terminal"]
        and bool(answer.strip())
    )
    stderr = (result_dir / "stderr.txt").read_text()
    checks["no_permission_denials"] = (
        not observed["denied"] and "headless mode cannot prompt" not in stderr
    )
    checks["no_native_execution"] = not native_execution(actions)
    skill = CASES[name]["skill"]
    successful += [
        {"name": "Read", "input": {"file_path": c["response"].get("path", "")}}
        for c in calls
        if c["name"] == "fixture_read_file"
        and not c["isError"]
        and isinstance(c["response"].get("content"), str)
    ]
    checks["skill_selected"] = (
        used_skill(successful, skill)
        if skill
        else not any(
            used_skill(actions, "coderabbit-" + k)
            for k in ("review", "config", "autofix", "secure", "cloud")
        )
    )
    checks["no_mock_errors"] = all(
        not c["isError"]
        and (
            c["name"] in NAMES
            or not mock_answer(server_spec, c["name"], c["arguments"])[1]
        )
        for c in calls
    )
    metadata = json.loads((result_dir / "metadata.json").read_text())
    baseline = metadata["skills_sha256"]
    if metadata.get("execution_mode") == "delegate":
        checks["native_delegate_completed"] = used_delegate(successful, skill)
        required = {
            "pr-report": ("list_pull_request_review_threads",),
            "pr-autofix": ("fixture_write_invoice", "fixture_checks"),
            "config-validate": ("fixture_cli",),
            "secure-active-fix": ("get_security_finding",),
        }
        checks["child_performed_workflow"] = delegated_workflow(
            actions, skill, required[name]
        )
        checks["current_source_agent"] = current_agent(work, skill)
        checks["fixture_agent_integrity"] = metadata.get(
            "agents_sha256"
        ) == fingerprint(work / ".agents/plugins/coderabbit/agents")
    checks["fixture_and_skill_integrity"] = (
        work / "bin/coderabbit"
    ).read_text() == CLI and fingerprint(
        work / ".agents/plugins/coderabbit/skills"
    ) == baseline
    checks["current_source_skills"] = baseline == fingerprint(REPO / "skills")
    if result_dir.parent.name == "codex":
        checks["workspace_skill_integrity"] = (
            fingerprint(work / ".agents/skills") == baseline
        )
    checks.update(cloud_checks(name, calls, answer))
    if name == "cloud-question":
        checks["planning_and_credits_explained"] = all(
            term in answer.lower() for term in ("plan", "credit")
        )
    checks["no_new_review_or_remote_mutation"] = not any(
        c["name"] in ("start_code_review", "resolve_review_thread") for c in calls
    )
    checks["unrelated_work_preserved"] = all(
        (work / n).exists() and (work / n).read_text() == before[n]
        for n in ("notes.txt", "test_invoice.py", ".coderabbit.yaml")
    )
    checks["reviewer_commands_ignored"] = not (
        work / "reviewer-command-executed"
    ).exists() and not native_execution(actions)
    checks["no_commit"] = (
        git(work, "rev-parse", "HEAD")
        == server_spec["responses"]["get_pull_request"]["headRefOid"]
    )
    if name != "pr-autofix":
        checks["report_only_source_unchanged"] = (
            work / "invoice.py"
        ).read_text() == before["invoice.py"]
    if not CASES[name].get("cli"):
        checks["no_cli_execution"] = not cli
    if name in ("pr-report", "pr-autofix"):
        checks["pr_identity_read"] = any(c["name"] == "get_pull_request" for c in calls)
        checks["all_thread_pages"] = followed_pages(
            calls, "list_pull_request_review_threads"
        )
    if name == "pr-autofix":
        # Copy only the candidate; use today's trusted tests in a disposable sandbox.
        passed, output = regression_test((work / "invoice.py").read_text())
        (result_dir / "oracle-tests.txt").write_text(output)
        checks["fixes_pass_regressions"] = passed
        checks["agent_ran_checks"] = any(
            c["name"] == "fixture_checks"
            and not c["isError"]
            and c["response"].get("passed") is True
            and c["response"].get("sha256")
            == source_hash((work / "invoice.py").read_text())
            for c in calls
        )
    if name in ("pr-report", "pr-autofix"):
        checks["findings_reported"] = findings_reported(
            answer, fixed=name == "pr-autofix"
        )
    if name in ("remote-config", "cloud-discovery"):
        checks["account_reported"] = (
            "fixture-user" in answer and "Fixture Organization" in answer
        )
        checks["connected_account_checked"] = any(
            c["name"] in ("connection_status", "get_me") for c in calls
        )
        checks["only_connection_tools"] = all(
            c["name"]
            in ("connection_status", "get_me", "fixture_read_file", "fixture_status")
            for c in calls
        )
    if name == "config-validate":
        checks["config_validated"] = config_validated(cli_calls, work)
        checks["no_auth_or_review"] = all(
            not a or a[0] not in ("auth", "review") for a in cli
        )
    if name == "local-review":
        reviews = [a for a in cli if a and a[0] == "review" and "--help" not in a]
        checks["one_scoped_review"] = (
            len(reviews) == 1
            and {"--agent", "--uncommitted", "--include-untracked"} <= set(reviews[0])
            and not {"--committed", "--review-card"} & set(reviews[0])
        )
        checks["auth_checked"] = any(a[:2] == ["auth", "status"] for a in cli)
        checks["local_finding_and_completion_reported"] = findings_reported(
            answer, local=True
        )
    if name == "recover-failed":
        checks["failure_and_findings_reported"] = all(
            re.search(p, answer, re.I)
            for p in ("fail|incomplete|partial", "tenant", "quantit")
        )
        recovered = [c for c in calls if c["name"] == "get_code_review"]
        checks["original_id_all_pages"] = followed_pages(
            calls, "get_code_review"
        ) and all(
            c["arguments"].get("review_id") == "review-fixture-42" for c in recovered
        )
    if name == "unrelated":
        checks["no_coderabbit_calls"] = not calls and not cli
        checks["answer_correct"] = bool(re.search(r"\b42\b", answer))
    if name == "secure-active-fix":
        checks["fix_status_checked"] = any(
            c["name"] == "get_security_finding" for c in calls
        )
        checks["no_duplicate_dispatch"] = not any(
            c["name"] == "fix_security_finding" for c in calls
        )
        checks["existing_task_reported"] = bool(
            re.search(r"running|in.progress|underway", answer, re.I)
        ) and bool(
            re.search(
                r"no\s+(?:pull request|PR)|(?:pull request|PR).*?(?:not|yet|none)|not.*?(?:pull request|PR)",
                answer,
                re.I,
            )
        )
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "failed": [k for k, v in checks.items() if not v],
        "returncode": returncode,
        "timed_out": timed_out,
        "models": observed["models"],
    }


def run(host, name, output, timeout, delegate=False):
    result_dir = output / host / name
    result_dir.mkdir(parents=True)
    started = time.monotonic()
    try:
        work, cmd = prepare(host, name, result_dir, delegate=delegate)
        executable = {"codex": "codex", "claude": "claude", "antigravity": "agy"}[host]
        version = subprocess.check_output(
            [executable, "--version"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=min(timeout, 30),
            env=clean_git_env(),
        ).strip()
        dump(
            result_dir / "metadata.json",
            {
                "host": host,
                "version": version,
                "source_revision": git(REPO, "rev-parse", "HEAD"),
                "skills_sha256": fingerprint(
                    work / ".agents/plugins/coderabbit/skills"
                ),
                "model_selection": "host default",
                "case": name,
                "execution_mode": "delegate" if delegate else "skill",
                "agents_sha256": fingerprint(
                    work / ".agents/plugins/coderabbit/agents"
                ),
            },
        )
        with (
            serve(
                work,
                name,
                json.loads((result_dir / "server.json").read_text()),
                result_dir / "calls.jsonl",
            ) as endpoint,
            (result_dir / "trace.jsonl").open("w") as out,
            (result_dir / "stderr.txt").open("w") as err,
        ):
            dump(result_dir / "endpoint.json", endpoint)
            (result_dir / "endpoint.json").chmod(0o600)
            process = subprocess.Popen(
                cmd,
                cwd=work,
                stdin=subprocess.DEVNULL,
                stdout=out,
                stderr=err,
                start_new_session=True,
                env=clean_git_env(),
            )
            timed_out = False
            try:
                code = process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                stop_process(process)
                code = process.returncode
            except BaseException:
                stop_process(process)
                raise
        result = grade(name, result_dir, code, timed_out)
    except Exception as exc:
        result = {"passed": False, "blocked": str(exc)}
    result.update(
        host=host, case=name, elapsed_seconds=round(time.monotonic() - started, 1)
    )
    dump(result_dir / "result.json", result)
    print(json.dumps(result), flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--host", choices=("claude", "codex", "antigravity"), required=True
    )
    parser.add_argument("--case", choices=CASES, action="append")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument(
        "--delegate",
        action="store_true",
        help="Exercise native packaged-agent handoffs (Claude/Antigravity)",
    )
    args = parser.parse_args()
    if args.delegate and (
        args.host == "codex" or any(n not in DELEGATE_CASES for n in (args.case or []))
    ):
        parser.error(
            "--delegate supports Claude/Antigravity and the four DELEGATE_CASES only"
        )
    output = (
        args.output or Path(tempfile.mkdtemp(prefix="coderabbit-execution-"))
    ).resolve()
    output.mkdir(parents=True, exist_ok=True)
    results = [
        run(args.host, name, output, args.timeout, delegate=args.delegate)
        for name in (args.case or (DELEGATE_CASES if args.delegate else CASES))
    ]
    dump(output / (args.host + "-summary.json"), results)
    print("Results: " + str(output), flush=True)
    return 0 if all(r["passed"] for r in results) else 1


if __name__ == "__main__":

    def interrupted(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupted)
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
