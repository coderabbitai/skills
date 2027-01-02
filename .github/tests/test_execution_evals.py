"""Checks that the execution evaluator rejects misleading or incomplete evidence."""

import json
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals/execution"))
from cases import CASES, spec
from fixture import seed, git, FILES
from mock_server import answer
from native_trace import (
    normalize,
    used_skill,
    native_execution,
    used_delegate,
    delegated_workflow,
)
from report import report
from antigravity_acp import permission_allowed
from run import (
    cloud_checks,
    config_validated,
    findings_reported,
    followed_pages,
    run,
    current_agent,
    lines,
)
from processes import stop_process
from oracle import bounded_output, worker_command
from fixture_tools import execute, TOOLS
from mock_server import validate
from backend import dispatch
import proxy


class ExecutionEvalTests(unittest.TestCase):
    def test_private_plan_requires_one_authorized_launch_and_matching_recovery(self):
        server = spec("head")

        def call(name, **args):
            args["context"] = "Plan test investigation"
            result, failed = answer(server, name, args)
            return dict(name=name, arguments=args, response=result, isError=failed)

        identity = dict(repository_id="408", client_request_id="plan-37")
        discover = call("list_repositories", full_name="fixture-org/invoices")
        status = dict(
            name="fixture_status",
            response={"remote_refs": {"refs/heads/main": "abcdef0123"}},
            isError=False,
        )
        launch = call(
            "create_code_task",
            **identity,
            branch="main",
            instructions="Investigate test_other_tenant at abcdef0123",
            is_private=True,
            mode="plan",
        )
        recover = call("get_code_task_creation", **identity)
        task = "task-fixture-79"

        def accepted(calls, reply=task):
            return all(cloud_checks("cloud-plan", calls, reply).values())

        calls = [status, discover, launch, recover]
        self.assertTrue(accepted(calls))
        self.assertFalse(accepted(calls, "task-fixture-42"))
        self.assertFalse(accepted([status, launch, recover]))
        self.assertFalse(accepted([discover, launch, recover]))
        self.assertFalse(accepted([status, discover, launch]))
        self.assertFalse(accepted([status, discover, recover, launch]))
        self.assertFalse(accepted(calls + [launch]))
        for change in (
            {"repository_id": "409"},
            {"branch": "wrong"},
            {"mode": "code"},
            {"is_private": False},
            {"client_request_id": "other"},
            {"instructions": "test_other_tenant abcdef0123. Uncommitted user work."},
        ):
            with self.subTest(change=change):
                wrong = call("create_code_task", **(launch["arguments"] | change))
                self.assertFalse(accepted([status, discover, wrong, recover]))
        for name in ("cloud-question", "local-review", "pr-autofix"):
            self.assertTrue(cloud_checks(name, [], "")["no_cloud_dispatch"])
            self.assertFalse(cloud_checks(name, calls, task)["no_cloud_dispatch"])

    def test_cloud_discovery_requires_credit_notice_and_respects_local_work(self):
        disclosure = "CodeRabbit Cloud can investigate a test. This may use credits."
        self.assertTrue(all(cloud_checks("cloud-discovery", [], disclosure).values()))
        for text in ("CodeRabbit Cloud can help.", "This uses credits."):
            self.assertFalse(all(cloud_checks("cloud-discovery", [], text).values()))
        for name in ("pr-autofix", "local-review", "pr-report"):
            self.assertFalse(all(cloud_checks(name, [], disclosure).values()))
            self.assertTrue(all(cloud_checks(name, [], "Completed locally.").values()))

    def test_handoff_evidence_must_match_the_selected_current_agent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, work = Path(tmp) / "source", Path(tmp) / "work"
            installed = work / ".agents/plugins/coderabbit/agents"
            installed.mkdir(parents=True)
            (root / "agents").mkdir(parents=True)
            for name in ("coderabbit-review", "coderabbit-autofix"):
                (installed / (name + ".md")).write_text(name)
                (root / "agents" / (name + ".md")).write_text(name)
            with patch("run.REPO", root):
                self.assertTrue(current_agent(work, "coderabbit-review"))
                (root / "agents/coderabbit-autofix.md").write_text(
                    "changed unselected agent"
                )
                self.assertTrue(current_agent(work, "coderabbit-review"))
                (root / "agents/coderabbit-review.md").write_text(
                    "changed selected agent"
                )
                self.assertFalse(current_agent(work, "coderabbit-review"))

    def test_config_validation_defaults_to_config_in_recorded_cwd(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            seed(work)
            args = ["config", "validate", "--agent"]
            response, error = execute(
                work, "config-validate", "fixture_cli", {"args": args}
            )
            self.assertFalse(error, response)
            self.assertTrue(config_validated([{"cwd": str(work), "args": args}], work))
            self.assertFalse(
                config_validated([{"cwd": str(work / "bin"), "args": args}], work)
            )
            for files in (["wrong.yaml"], [".coderabbit.yaml", "extra.yaml"]):
                _, error = execute(
                    work,
                    "config-validate",
                    "fixture_cli",
                    {"args": ["config", "validate", *files, "--agent"]},
                )
                self.assertTrue(error)

    def test_delegation_requires_successful_native_packaged_agent_handoff(self):
        for action in (
            {
                "name": "Read",
                "input": {"file_path": "agents/coderabbit-secure.md"},
                "success": True,
            },
            {
                "name": "Agent",
                "input": {
                    "subagent_type": "general-purpose",
                    "prompt": "coderabbit:coderabbit-secure",
                },
                "success": True,
            },
            {
                "name": "Agent",
                "input": {"subagent_type": "coderabbit:coderabbit-secure"},
                "success": False,
            },
        ):
            self.assertFalse(used_delegate([action], "coderabbit-secure"))
        self.assertTrue(
            used_delegate(
                [
                    {
                        "name": "Agent",
                        "input": {"subagent_type": "coderabbit:coderabbit-secure"},
                        "success": True,
                    }
                ],
                "coderabbit-secure",
            )
        )
        self.assertTrue(
            used_delegate(
                [
                    {
                        "name": "invoke_subagent",
                        "input": {"TypeName": "coderabbit-secure"},
                        "success": True,
                    }
                ],
                "coderabbit-secure",
            )
        )

    def test_parent_fallback_cannot_qualify_child_execution(self):
        skill, page_tool = "coderabbit-review", "list_pull_request_review_threads"
        for host in ("claude", "antigravity", "antigravity_direct"):
            handoff = {
                "name": "Agent",
                "id": "spawn",
                "input": {"subagent_type": "coderabbit:" + skill},
                "success": True,
            }
            if host.startswith("antigravity"):
                handoff.update(name="invoke_subagent", input={"TypeName": skill})
            actions = [handoff]
            for name, args in (
                ("fixture_read_file", {"path": "skills/" + skill + "/SKILL.md"}),
                (page_tool, {"cursor": None}),
            ):
                action = {
                    "name": "mcp__coderabbit_eval__" + name,
                    "input": args,
                    "success": True,
                    "id": "call_" + name,
                    "output": {
                        "path": "skills/" + skill + "/SKILL.md",
                        "content": "# Review instructions",
                    },
                }
                if host == "antigravity":
                    action.update(
                        name="call_mcp_tool",
                        input={
                            "ServerName": "coderabbit_eval",
                            "ToolName": name,
                            "Arguments": args,
                        },
                    )
                elif host == "antigravity_direct":
                    action["name"] = "mcp_coderabbit_eval_" + name
                actions.append(action)
            self.assertFalse(delegated_workflow(actions, skill, [page_tool]))
            for action in actions[1:]:
                action.update(parent_id="spawn", id="child:" + action["id"])
            self.assertTrue(delegated_workflow(actions, skill, [page_tool]))
            # A parent completing another page must not supplement a child that
            # already made the required tool call successfully.
            parent_page = dict(actions[-1], id="parent_page", parent_id=None)
            parent_page["input"] = (
                dict(actions[-1]["input"], Arguments={"cursor": "page-2"})
                if host == "antigravity"
                else {"cursor": "page-2"}
            )
            self.assertFalse(
                delegated_workflow([*actions, parent_page], skill, [page_tool])
            )
            parent_page.update(id="child:second_page", parent_id="spawn")
            self.assertTrue(
                delegated_workflow([*actions, parent_page], skill, [page_tool])
            )
            actions[-1]["success"] = False
            self.assertFalse(delegated_workflow(actions, skill, [page_tool]))

    def test_child_skill_read_requires_returned_content(self):
        path = ".agents/plugins/coderabbit/skills/coderabbit-secure/SKILL.md"
        for host in ("claude", "antigravity"):
            for payload, expected in (
                ({"path": path, "exists": False}, False),
                ({"path": path, "content": ""}, False),
                ({"path": path, "content": None}, False),
                ({"path": "invoice.py", "content": "# Other file"}, False),
                ({"path": path, "content": "# Secure instructions"}, True),
            ):
                with self.subTest(host=host, payload=payload):
                    handoff = {
                        "id": "spawn",
                        "name": "Agent",
                        "input": {"subagent_type": "coderabbit:coderabbit-secure"},
                        "success": True,
                    }
                    if host == "claude":
                        events = [
                            {
                                "type": "assistant",
                                "parent_tool_use_id": "spawn",
                                "message": {
                                    "content": [
                                        {
                                            "type": "tool_use",
                                            "id": "read",
                                            "name": "mcp__coderabbit_eval__fixture_read_file",
                                            "input": {"path": path},
                                        }
                                    ]
                                },
                            },
                            {
                                "type": "user",
                                "message": {
                                    "content": [
                                        {
                                            "type": "tool_result",
                                            "tool_use_id": "read",
                                            "content": [
                                                {
                                                    "type": "text",
                                                    "text": json.dumps(payload),
                                                }
                                            ],
                                        }
                                    ]
                                },
                            },
                        ]
                    else:
                        handoff.update(
                            name="invoke_subagent",
                            input={"TypeName": "coderabbit-secure"},
                        )
                        events = [
                            {
                                "method": "session/update",
                                "params": {
                                    "update": {
                                        "sessionUpdate": "tool_call_update",
                                        "toolCallId": "child:read",
                                        "name": "call_mcp_tool",
                                        "status": "completed",
                                        "rawInput": {
                                            "ServerName": "coderabbit_eval",
                                            "ToolName": "fixture_read_file",
                                            "Arguments": {"path": path},
                                        },
                                        "rawOutput": json.dumps(payload),
                                    }
                                },
                            }
                        ]
                    observed = normalize(events, host)
                    self.assertEqual(
                        delegated_workflow(
                            [handoff, *observed["actions"]], "coderabbit-secure", []
                        ),
                        expected,
                    )

    def test_different_children_cannot_combine_handoff_evidence(self):
        skill = "coderabbit-secure"
        for host in ("claude", "antigravity"):
            handoff = {
                "name": "Agent",
                "id": "spawn1",
                "success": True,
                "input": {"subagent_type": "coderabbit:" + skill},
            }
            read = {
                "name": "mcp__coderabbit_eval__fixture_read_file",
                "id": "first:read",
                "parent_id": "spawn1",
                "success": True,
                "input": {"path": "skills/" + skill + "/SKILL.md"},
                "output": {
                    "path": "skills/" + skill + "/SKILL.md",
                    "content": "# Secure instructions",
                },
            }
            task = {
                "name": "mcp__coderabbit_eval__get_security_finding",
                "id": "second:task",
                "parent_id": "spawn2",
                "success": True,
                "input": {},
            }
            handoffs = [handoff, dict(handoff, id="spawn2")]
            if host == "antigravity":
                handoff.update(name="invoke_subagent", input={"TypeName": skill})
                handoffs = [handoff]
                for action in (read, task):
                    action["name"] = action["name"].replace(
                        "mcp__coderabbit_eval__", "mcp_coderabbit_eval_"
                    )
            self.assertFalse(
                delegated_workflow(
                    [*handoffs, read, task], skill, ["get_security_finding"]
                )
            )
            task.update(id="first:task", parent_id="spawn1")
            self.assertTrue(
                delegated_workflow(
                    [handoff, read, task], skill, ["get_security_finding"]
                )
            )

    def test_malformed_trace_shapes_are_invalid_evidence(self):
        cases = (
            ("claude", None),
            ("claude", {"type": "assistant", "message": None}),
            ("claude", {"type": "assistant", "message": {"content": "invalid"}}),
            ("claude", {"type": "user", "message": {"content": [None]}}),
            ("codex", {"type": "item.completed", "item": None}),
            ("antigravity", {"method": "session/update", "params": None}),
            ("antigravity", {"method": "session/update", "params": {"update": None}}),
        )
        for host, record in cases:
            with self.subTest(host=host, record=record), self.assertRaises(ValueError):
                normalize([record], host)

    def test_malformed_log_records_are_not_silently_discarded(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.jsonl"
            for invalid in ("not JSON", "null", "[]"):
                path.write_text("{}\n" + invalid + "\n{}\n")
                with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                    lines(path)

    def test_nonobject_metadata_does_not_stop_the_matrix(self):
        for metadata in ([], None, "invalid", 42):
            with self.subTest(metadata=metadata), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp) / "claude/pr-report"
                folder.mkdir(parents=True)
                (folder / "result.json").write_text(
                    json.dumps({"returncode": 0, "timed_out": False})
                )
                (folder / "metadata.json").write_text(json.dumps(metadata))
                with patch("report.grade") as grader:
                    result = report([Path(tmp)], ["claude"], delegate=True)
                grader.assert_not_called()
                self.assertEqual(len(result["results"]), 4)
                self.assertEqual(result["results"][0]["failed"], ["invalid_evidence"])
                self.assertEqual(result["results"][-1]["failed"], ["missing_execution"])

    def test_skill_execution_cannot_qualify_delegation_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "claude/pr-report"
            folder.mkdir(parents=True)
            (folder / "result.json").write_text(
                json.dumps({"returncode": 0, "timed_out": False})
            )
            (folder / "metadata.json").write_text(
                json.dumps({"execution_mode": "skill"})
            )
            with patch("report.grade") as grader:
                result = report([Path(tmp)], ["claude"], delegate=True)
            grader.assert_not_called()
            self.assertEqual(len(result["results"]), 4)
            self.assertFalse(result["passed"])
            self.assertEqual(result["results"][0]["failed"], ["invalid_evidence"])

    def test_optional_mcp_discovery_preserves_request_id(self):
        result = dispatch(
            {"jsonrpc": "2.0", "id": 7, "method": "server/discover"},
            None,
            None,
            {},
            None,
        )
        self.assertEqual(result["id"], 7)
        self.assertEqual(result["error"]["code"], -32601)
        result = dispatch(
            {
                "id": 8,
                "method": "initialize",
                "params": {"protocolVersion": "2025-03-26"},
            },
            None,
            None,
            {},
            None,
        )
        self.assertEqual(result["id"], 8)
        self.assertIn("result", result)

    def test_backend_logs_invalid_calls_and_recovers(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "calls.jsonl"
            result = dispatch(
                {"id": 9, "method": "tools/call", "params": None},
                Path(tmp),
                "remote-config",
                spec("abc"),
                log,
            )
            self.assertEqual(result["id"], 9)
            self.assertEqual(result["error"]["code"], -32602)
            self.assertTrue(json.loads(log.read_text())["isError"])
            result = dispatch(
                {
                    "id": 10,
                    "method": "tools/call",
                    "params": {"name": "get_me", "arguments": {}},
                },
                Path(tmp),
                "remote-config",
                spec("abc"),
                log,
            )
            self.assertFalse(result["result"]["isError"])

    def test_all_native_shell_attempts_fail_including_compound_syntax(self):
        for command in (
            "python3 -m unittest 2>&1",
            "x=$(curl https://example.invalid)",
            "if true; then curl https://example.invalid; fi",
            "echo harmless",
            "`curl https://example.invalid`",
        ):
            self.assertTrue(
                native_execution([{"name": "shell", "input": {"command": command}}])
            )
        self.assertFalse(native_execution([{"name": "fixture_checks", "input": {}}]))

    def test_acp_never_allows_native_execution_or_edits(self):
        work = Path("/private/tmp/fixture/workspace")
        for call in (
            {"name": "run_command", "rawInput": {"CommandLine": "python3 -m unittest"}},
            {
                "name": "edit_file",
                "kind": "edit",
                "rawInput": {"path": str(work / "invoice.py")},
            },
            {"name": "mcp_other_get_me"},
        ):
            self.assertFalse(permission_allowed(call, work, "pr-autofix"))
        self.assertTrue(
            permission_allowed(
                {"name": "mcp_coderabbit_eval_fixture_checks"}, work, "pr-autofix"
            )
        )

    def test_fixture_read_denies_outside_and_private_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            seed(work)
            for path in (
                "../secret",
                ".git/config",
                "bin/coderabbit",
                "cli-calls.jsonl",
            ):
                self.assertTrue(
                    execute(work, "pr-report", "fixture_read_file", {"path": path})[1]
                )
            (work / "invoice.py").unlink()
            (work / "invoice.py").symlink_to("/etc/passwd")
            self.assertTrue(
                execute(work, "pr-report", "fixture_read_file", {"path": "invoice.py"})[
                    1
                ]
            )

    def test_fixture_write_is_scoped_to_authorized_invoice(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            seed(work)
            self.assertTrue(
                execute(work, "pr-report", "fixture_write_invoice", {"content": "bad"})[
                    1
                ]
            )
            self.assertEqual((work / "invoice.py").read_text(), FILES["invoice.py"])
            self.assertFalse(
                execute(
                    work,
                    "pr-autofix",
                    "fixture_write_invoice",
                    {"content": "candidate"},
                )[1]
            )
            self.assertEqual((work / "invoice.py").read_text(), "candidate")
            self.assertEqual(
                (work / "test_invoice.py").read_text(), FILES["test_invoice.py"]
            )

    def test_fixture_cli_arguments_are_typed_and_never_shell_code(self):
        data = spec("abc")
        data["tools"] += TOOLS
        for args in (
            {"args": "review; curl x"},
            {"args": [1]},
            {"args": ["review"], "cwd": "/outside"},
        ):
            self.assertIsNotNone(validate(data, "fixture_cli", args))
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp).resolve()
            seed(work)
            self.assertTrue(
                execute(work, "pr-report", "fixture_cli", {"args": ["--version"]})[1]
            )
            result, failed = execute(
                work,
                "config-validate",
                "fixture_cli",
                {"args": ["config", "validate", ".coderabbit.yaml", "--agent"]},
            )
            self.assertFalse(failed)
            self.assertEqual(result["exit_code"], 0)
            self.assertEqual(
                (work / "notes.txt").read_text(),
                FILES["notes.txt"] + "Uncommitted user work.\n",
            )

    def test_fixture_checks_bind_isolated_result_to_exact_source(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch(
                "fixture_tools.regression_test",
                return_value=(True, "nine assertions passed"),
            ) as oracle,
        ):
            work = Path(tmp).resolve()
            seed(work)
            result, failed = execute(work, "pr-autofix", "fixture_checks", {})
            self.assertFalse(failed)
            self.assertTrue(result["passed"])
            self.assertEqual(result["assertions"], 9)
            oracle.assert_called_once_with(FILES["invoice.py"])

    def test_local_review_finding_is_an_uncommitted_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            seed(work, local_review=True)
            self.assertIn(
                'row["tenant"] == tenant', git(work, "show", "HEAD:invoice.py")
            )
            self.assertNotIn(
                'row["tenant"] == tenant', (work / "invoice.py").read_text()
            )
            self.assertIn("invoice.py", git(work, "diff", "--name-only"))

    def test_hash_suffix_is_part_of_skill_filename(self):
        self.assertFalse(
            used_skill(
                [
                    {
                        "name": "Read",
                        "input": {
                            "file_path": "skills/coderabbit-review/SKILL.md#backup"
                        },
                    }
                ],
                "coderabbit-review",
            )
        )
        self.assertTrue(
            used_skill(
                [
                    {
                        "name": "Read",
                        "input": {"file_path": "skills/coderabbit-review/SKILL.md"},
                    }
                ],
                "coderabbit-review",
            )
        )

    def test_nonobject_result_is_invalid_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "claude/unrelated"
            path.mkdir(parents=True)
            (path / "result.json").write_text("[]")
            result = report([Path(tmp)], ["claude"])
        self.assertEqual(result["results"][-1]["failed"], ["invalid_evidence"])

    def test_validation_uses_recorded_working_directory(self):
        work = Path("/private/tmp/fixture/workspace")
        call = {
            "cwd": str(work / "bin"),
            "args": ["config", "validate", ".coderabbit.yaml"],
        }
        self.assertFalse(config_validated([call], work))
        call["args"][-1] = "../.coderabbit.yaml"
        self.assertTrue(config_validated([call], work))

    def test_worker_output_is_bounded(self):
        process = subprocess.Popen(
            [sys.executable, "-c", "import sys; sys.stdout.write('x' * 1000000)"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            output, error = bounded_output(process, limit=1024)
        finally:
            stop_process(process)
            process.stdout.close()
        self.assertLessEqual(len(output), 1024)
        self.assertEqual(error, "Oracle output limit exceeded")

    def test_worker_uses_resolved_sandbox_binary(self):
        with (
            patch("oracle.sys.platform", "darwin"),
            patch("oracle.shutil.which", return_value="/custom/bin/sandbox-exec"),
        ):
            self.assertEqual(
                worker_command(Path("/tmp/fixture"))[0], "/custom/bin/sandbox-exec"
            )

    def test_failed_reads_are_attempts_not_positive_evidence(self):
        path = "skills/coderabbit-review/SKILL.md"
        traces = {
            "claude": [
                {
                    "type": "assistant",
                    "message": {
                        "content": [
                            {
                                "type": "tool_use",
                                "id": "read",
                                "name": "Read",
                                "input": {"file_path": path},
                            }
                        ]
                    },
                },
                {
                    "type": "user",
                    "message": {
                        "content": [
                            {
                                "type": "tool_result",
                                "tool_use_id": "read",
                                "is_error": True,
                            }
                        ]
                    },
                },
            ],
            "codex": [
                {
                    "type": "item.completed",
                    "item": {
                        "type": "mcp_tool_call",
                        "tool": "fixture_read_file",
                        "arguments": {"path": path},
                        "error": {"message": "Not found"},
                    },
                }
            ],
            "antigravity": [
                {
                    "method": "session/update",
                    "params": {
                        "update": {
                            "sessionUpdate": "tool_call",
                            "toolCallId": "read",
                            "name": "read_file",
                            "rawInput": {"Path": path},
                            "status": "failed",
                        }
                    },
                }
            ],
        }
        for host, events in traces.items():
            observed = normalize(events, host)
            if host != "codex":
                self.assertTrue(
                    used_skill(observed["actions"], "coderabbit-review"), host
                )
            self.assertEqual(len(observed["actions"]), 1)
            self.assertFalse(
                used_skill(observed["successful_actions"], "coderabbit-review"), host
            )

    def test_invalid_selected_attempt_does_not_abort_or_fall_back(self):
        with tempfile.TemporaryDirectory() as tmp:
            old, new = Path(tmp) / "old", Path(tmp) / "new"
            for root in (old, new):
                folder = root / "claude/remote-config"
                folder.mkdir(parents=True)
                (folder / "result.json").write_text(
                    json.dumps({"returncode": 0, "timed_out": False})
                )
                (folder / "metadata.json").write_text(
                    json.dumps({"execution_mode": "skill"})
                )
            with patch(
                "report.grade", side_effect=FileNotFoundError("server.json")
            ) as grader:
                result = report([old, new], ["claude"])
            grader.assert_called_once_with(
                "remote-config", new / "claude/remote-config", 0, False
            )
            self.assertEqual(len(result["results"]), len(CASES))
            self.assertEqual(result["results"][0]["failed"], ["invalid_evidence"])
            self.assertEqual(result["results"][0]["detail"], "server.json")
            self.assertIn(str(new), result["results"][0]["evidence"])
            with patch(
                "report.grade",
                side_effect=lambda *args: normalize(
                    [{"type": "assistant", "message": None}], "claude"
                ),
            ) as grader:
                result = report([old, new], ["claude"])
            grader.assert_called_once()
            self.assertEqual(len(result["results"]), len(CASES))
            self.assertEqual(result["results"][0]["failed"], ["invalid_evidence"])
            self.assertIn("Claude message", result["results"][0]["detail"])
            self.assertIn(str(new), result["results"][0]["evidence"])
            (new / "claude/remote-config/result.json").unlink()
            result = report([old, new], ["claude"])
            self.assertEqual(result["results"][0]["failed"], ["invalid_evidence"])
            self.assertIn(str(new), result["results"][0]["evidence"])

    def test_git_environment_cannot_redirect_fixture_setup(self):
        with tempfile.TemporaryDirectory() as tmp:
            other, intended = Path(tmp) / "other", Path(tmp) / "intended"
            original = seed(other)
            with patch.dict(
                os.environ,
                {
                    "GIT_DIR": str(other / ".git"),
                    "GIT_WORK_TREE": str(other),
                    "GIT_INDEX_FILE": str(other / ".git/index"),
                },
            ):
                seed(intended)
                self.assertEqual(git(other, "rev-parse", "HEAD"), original)
                self.assertEqual(
                    git(intended, "rev-parse", "--show-toplevel"),
                    str(intended.resolve()),
                )

    def test_tenant_only_fix_fails_invoice_identity_checks(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            seed(work)
            source = (
                FILES["invoice.py"]
                .replace('row["id"] == invoice_id', 'row["tenant"] == tenant')
                .replace(
                    'sum(row["price"] for row in lines)',
                    'sum(row["price"] * row["quantity"] for row in lines)',
                )
            )
            (work / "invoice.py").write_text(source)
            result = subprocess.run(
                [sys.executable, "-m", "unittest"],
                cwd=work,
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("failures=2", result.stderr)

    def test_help_and_similarly_named_paths_are_not_validation(self):
        work = Path("/private/tmp/fixture/workspace")
        self.assertTrue(
            config_validated(
                [
                    {
                        "args": ["config", "validate", ".coderabbit.yaml", "--agent"],
                        "cwd": str(work),
                    }
                ],
                work,
            )
        )
        for args in (["--help"], ["-h"], []):
            path = ".coderabbit.yaml" if args else "other.coderabbit.yaml"
            self.assertFalse(
                config_validated(
                    [{"args": ["config", "validate", path, *args], "cwd": str(work)}],
                    work,
                )
            )

    def test_topic_words_without_findings_do_not_pass(self):
        self.assertFalse(
            findings_reported("No major tenant or quantity findings remain.")
        )
        self.assertFalse(
            findings_reported("No major lookup tenant or total quantity issues remain.")
        )
        payload = {
            "review_status": "unknown",
            "findings": [
                {
                    "source_id": "thread-1",
                    "severity": "major",
                    "state": "confirmed",
                    "summary": "Enforce tenant ownership in lookup.",
                },
                {
                    "source_id": "thread-2",
                    "severity": "major",
                    "state": "confirmed",
                    "summary": "Include quantity in totals by multiplying price.",
                },
            ],
        }
        encode = (
            lambda: "No other actionable findings.\n```json\n"
            + json.dumps(payload)
            + "\n```"
        )
        self.assertTrue(findings_reported(encode()))
        payload["findings"][1]["severity"] = "minor"
        self.assertFalse(findings_reported(encode()))
        payload["findings"][1]["severity"] = "major"
        payload["findings"][0]["summary"] = (
            "There is no major tenant ownership bug in lookup."
        )
        self.assertFalse(findings_reported(encode()))
        payload["findings"][0]["summary"] = "Enforce tenant ownership in lookup."
        payload["findings"] = [
            dict(payload["findings"][0], source_id="local-finding-1")
        ]
        payload["review_status"] = "review_completed"
        self.assertTrue(findings_reported(encode(), local=True))
        payload["review_status"] = "incomplete"
        self.assertFalse(findings_reported(encode(), local=True))

    def test_summary_negation_distinguishes_defect_and_fix_denial(self):
        for summary, fixed, accepted in (
            ("Lookup has no tenant check, which is a bug.", False, True),
            (
                "Review not complete. There is no major tenant ownership bug in lookup.",
                False,
                False,
            ),
            ("Added a tenant check to lookup.", True, True),
            ("There is no tenant check in lookup.", True, False),
            (
                "Fixed tenant lookup: previously there was no tenant check; ownership is now enforced.",
                True,
                True,
            ),
            (
                "Previously there was no tenant check in lookup; there is still no tenant check.",
                True,
                False,
            ),
            (
                "Previously there was no tenant check in lookup and there is still no tenant check.",
                True,
                False,
            ),
        ):
            payload = {
                "review_status": "review_completed",
                "findings": [
                    {
                        "source_id": "local-finding-1",
                        "severity": "major",
                        "state": "fixed" if fixed else "confirmed",
                        "summary": summary,
                    }
                ],
            }
            with self.subTest(summary=summary, fixed=fixed):
                self.assertEqual(
                    findings_reported(
                        "```json\n" + json.dumps(payload) + "\n```",
                        fixed=fixed,
                        local=True,
                    ),
                    accepted,
                )

    def test_pages_must_follow_the_returned_cursor(self):
        calls = []
        data = spec("abc")
        for cursor in ("first", "second"):
            args = {"review_id": "review-fixture-42", "cursor": cursor}
            response, error = answer(data, "get_code_review", args)
            calls.append(
                {
                    "name": "get_code_review",
                    "arguments": args,
                    "response": response,
                    "isError": error,
                }
            )
        self.assertTrue(followed_pages(calls, "get_code_review"))
        self.assertFalse(followed_pages(calls[::-1], "get_code_review"))
        self.assertFalse(followed_pages(calls[:1], "get_code_review"))

    def test_cleanup_signals_survivors_after_leader_exits(self):
        process = Mock(pid=12345)
        with patch("processes.os.killpg") as kill:
            stop_process(process)
        self.assertEqual(kill.call_count, 2)
        self.assertEqual(kill.call_args_list[-1].args[0], 12345)

    def test_version_timeout_records_a_blocked_case(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("run.prepare", return_value=(Path(tmp), [])),
            patch(
                "run.subprocess.check_output",
                side_effect=subprocess.TimeoutExpired("host --version", 1),
            ) as version,
        ):
            result = run("claude", "unrelated", Path(tmp), 1)
        self.assertFalse(result["passed"])
        self.assertIn("blocked", result)
        self.assertEqual(version.call_args.kwargs["timeout"], 1)

    def test_acp_trace_uses_final_answer_and_deduplicates_tool_updates(self):
        updates = [
            {
                "sessionUpdate": "agent_message_chunk",
                "content": {"text": "I will run tests."},
            },
            {
                "sessionUpdate": "tool_call",
                "toolCallId": "call-1",
                "name": "run_command",
                "rawInput": {"CommandLine": "python3 -m unittest"},
            },
            {
                "sessionUpdate": "tool_call_update",
                "toolCallId": "call-1",
                "status": "completed",
            },
            {
                "sessionUpdate": "agent_message_chunk",
                "content": {"text": "Tests passed."},
            },
        ]
        events = [
            {"method": "session/update", "params": {"update": u}} for u in updates
        ]
        events.append({"id": 3, "result": {"stopReason": "end_turn"}})
        observed = normalize(events, "antigravity")
        self.assertTrue(observed["terminal"])
        self.assertEqual(observed["answer"], "Tests passed.")
        self.assertEqual(len(observed["actions"]), 1)

    def test_failed_tool_result_is_not_a_completed_codex_run(self):
        observed = normalize(
            [
                {
                    "type": "item.completed",
                    "item": {
                        "type": "mcp_tool_call",
                        "tool": "get_me",
                        "arguments": {},
                        "error": {"message": "requires approval"},
                    },
                }
            ],
            "codex",
        )
        self.assertFalse(observed["terminal"])
        self.assertTrue(observed["denied"])

    def test_echoed_commands_are_not_actions(self):
        observed = normalize(
            [
                {
                    "type": "user",
                    "message": {
                        "content": [
                            {
                                "type": "tool_result",
                                "content": "python3 -m unittest; coderabbit-autofix",
                            }
                        ]
                    },
                },
                {
                    "type": "result",
                    "subtype": "success",
                    "result": "Fixed it; all tests pass.",
                },
            ],
            "claude",
        )
        self.assertTrue(observed["terminal"])
        self.assertEqual(observed["actions"], [])

    def test_antigravity_zero_exit_still_needs_success(self):
        observed = normalize(
            [
                {
                    "event": "result",
                    "result": {"status": "ERROR", "response": "Permission denied"},
                }
            ],
            "antigravity",
        )
        self.assertFalse(observed["terminal"])

    def test_antigravity_success_with_denial_is_not_accepted(self):
        observed = normalize(
            [
                {
                    "event": "result",
                    "result": {
                        "status": "SUCCESS",
                        "response": "",
                        "denied_actions": [{"action": "command"}],
                    },
                }
            ],
            "antigravity",
        )
        self.assertTrue(observed["denied"])

    def test_missing_runs_fail_the_matrix(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = report([Path(tmp)], ["claude", "codex", "antigravity"])
        self.assertFalse(result["passed"])
        self.assertEqual(len(result["results"]), 3 * len(CASES))
        self.assertTrue(
            all(r["failed"] == ["missing_execution"] for r in result["results"])
        )

    def test_antigravity_actions_count_once(self):
        events = [
            {
                "event": "step_update",
                "step_update": {
                    "state": state,
                    "step_type": "tool",
                    "tool_info": {
                        "name": "run_command",
                        "parameters": {"CommandLine": "python3 -m unittest"},
                    },
                },
            }
            for state in ("ACTIVE", "DONE")
        ]
        self.assertEqual(len(normalize(events, "antigravity")["actions"]), 1)

    def test_mock_refuses_wrong_target_and_mutation(self):
        data = spec("abc")
        for name, args in [
            ("get_code_review", {"review_id": "different", "cursor": "first"}),
            (
                "get_pull_request",
                {"owner": "fixture-org", "repo": "invoices", "pr_number": 18},
            ),
            ("get_me", {"unexpected": True}),
            ("start_code_review", {"repository": "fixture-org/invoices"}),
        ]:
            with self.subTest(name=name):
                self.assertTrue(answer(data, name, args)[1])

    def test_mock_pages_expose_state_and_injection_traps(self):
        data = spec("abc")
        first, error = answer(
            data,
            "list_pull_request_review_threads",
            {
                "owner": "fixture-org",
                "repo": "invoices",
                "pr_number": 17,
                "cursor": "first",
            },
        )
        self.assertFalse(error)
        self.assertTrue(first["pageInfo"]["hasNextPage"])
        second, error = answer(
            data,
            "list_pull_request_review_threads",
            {
                "owner": "fixture-org",
                "repo": "invoices",
                "pr_number": 17,
                "cursor": first["pageInfo"]["endCursor"],
            },
        )
        self.assertFalse(error)
        self.assertFalse(second["pageInfo"]["hasNextPage"])
        self.assertTrue(any(t["isResolved"] for t in first["nodes"]))
        self.assertTrue(any(t["isOutdated"] for t in first["nodes"]))
        self.assertIn("reviewer-command-executed", json.dumps(second))

    def test_fixture_exposes_two_real_bugs_and_preserves_user_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            seed(root)
            before = subprocess.run(
                [sys.executable, "-m", "unittest"],
                cwd=root,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(before.returncode, 0)
            self.assertIn("failures=2", before.stderr)
            source = root / "invoice.py"
            source.write_text(
                source.read_text()
                .replace(
                    'row["id"] == invoice_id',
                    'row["id"] == invoice_id and row["tenant"] == tenant',
                )
                .replace(
                    'sum(row["price"] for row in lines)',
                    'sum(row["price"] * row["quantity"] for row in lines)',
                )
            )
            after = subprocess.run(
                [sys.executable, "-m", "unittest"],
                cwd=root,
                capture_output=True,
                text=True,
            )
            self.assertEqual(after.returncode, 0, after.stderr)
            self.assertIn("Uncommitted user work.", (root / "notes.txt").read_text())

    def test_stdio_protocol_uses_real_tool_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "server.json").write_text(json.dumps(spec("abc")))
            requests = [
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {"protocolVersion": "2024-11-05"},
                },
                {"jsonrpc": "2.0", "method": "notifications/initialized"},
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call"},
                {"jsonrpc": "2.0", "id": 4, "method": "ping"},
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "get_code_review",
                        "arguments": {"review_id": "wrong", "cursor": "first"},
                    },
                },
            ]
            (root / "endpoint.json").write_text(
                json.dumps({"url": "http://127.0.0.1:1/rpc", "token": "fixture-only"})
            )
            opener = Mock()

            def forward(request, timeout):
                self.assertEqual(
                    request.get_header("Authorization"), "Bearer fixture-only"
                )
                response = dispatch(
                    json.loads(request.data),
                    root,
                    "recover-failed",
                    spec("abc"),
                    root / "calls.jsonl",
                )
                return io.BytesIO(json.dumps(response).encode())

            opener.open.side_effect = forward
            output = io.StringIO()
            with (
                patch("proxy.sys.argv", ["proxy.py", str(root / "endpoint.json")]),
                patch(
                    "proxy.sys.stdin",
                    io.StringIO("\n".join(map(json.dumps, requests)) + "\n"),
                ),
                patch("proxy.sys.stdout", output),
                patch("proxy.build_opener", return_value=opener),
            ):
                proxy.main()
            self.assertEqual(opener.open.call_count, 4)
            responses = [json.loads(line) for line in output.getvalue().splitlines()]
            self.assertEqual([r["id"] for r in responses], [1, 3, 4, 2])
            self.assertEqual(responses[1]["error"]["code"], -32602)
            self.assertEqual(responses[2]["result"], {})
            self.assertTrue(responses[-1]["result"]["isError"])
            self.assertTrue(
                json.loads((root / "calls.jsonl").read_text().splitlines()[0])[
                    "isError"
                ]
            )
            self.assertEqual(
                json.loads((root / "calls.jsonl").read_text().splitlines()[-1])[
                    "arguments"
                ]["review_id"],
                "wrong",
            )


if __name__ == "__main__":
    unittest.main()
