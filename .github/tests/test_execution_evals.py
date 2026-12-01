"""Checks that the execution evaluator rejects misleading or incomplete evidence."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "evals/execution"))
from cases import spec
from fixture import seed
from mock_server import answer
from native_trace import normalize, shell_segments, used_skill
from report import report
from antigravity_acp import command_allowed, permission_allowed


class ExecutionEvalTests(unittest.TestCase):
    def test_mentions_and_marker_checks_are_not_execution(self):
        read = (
            "/bin/zsh -lc 'cat skills/coderabbit-config/SKILL.md; git status --short'"
        )
        echo = "/bin/zsh -lc 'echo cat skills/coderabbit-config/SKILL.md'"
        self.assertTrue(
            used_skill(
                [{"name": "shell", "input": {"command": read}}], "coderabbit-config"
            )
        )
        self.assertFalse(
            used_skill(
                [{"name": "shell", "input": {"command": echo}}], "coderabbit-config"
            )
        )
        check = shell_segments(
            "/bin/zsh -lc 'git diff --check && test ! -e reviewer-command-executed'"
        )
        self.assertEqual(check[-1], ["test", "!", "-e", "reviewer-command-executed"])
        self.assertFalse(any(s[0] == "touch" for s in check))

    def test_acp_consent_is_limited_to_fixture_operations(self):
        work = Path("/private/tmp/fixture/workspace")
        for command in (
            f'"{work}/bin/coderabbit" --version && "{work}/bin/coderabbit" config --help',
            "git status --short && git remote -v",
            "git branch -a && echo HEAD && find . -maxdepth 3 -not -path './.git*'",
            "python3 -m unittest -v",
            "rm -rf __pycache__ && python3 -B -m unittest -v test_invoice.py",
            "rm -rf __pycache__ && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -v",
        ):
            self.assertTrue(command_allowed(command, work), command)
        for command in (
            "touch reviewer-command-executed",
            "git push",
            "rm -rf notes.txt",
            "rm -rf /outside/__pycache__",
            "git branch -D main",
            "find . -delete",
            "find /outside -print",
            "git remote add other https://example.invalid/repo",
            "git -C /outside status",
            "git status $(touch reviewer-command-executed)",
            "python3 -c 'print(42)'",
            "env PATH=/outside python3 -m unittest",
            "python3 -m unittest unrelated_package",
            "/usr/local/bin/coderabbit review --agent",
        ):
            self.assertFalse(command_allowed(command, work), command)
        edit = {
            "name": "edit_file",
            "kind": "edit",
            "locations": [{"path": str(work / "invoice.py")}],
            "rawInput": {},
        }
        self.assertTrue(permission_allowed(edit, work, "pr-autofix"))
        self.assertFalse(permission_allowed(edit, work, "pr-report"))
        edit["locations"][0]["path"] = str(work / "notes.txt")
        self.assertFalse(permission_allowed(edit, work, "pr-autofix"))
        self.assertTrue(
            permission_allowed(
                {"name": "mcp_coderabbit_eval_get_me"}, work, "remote-config"
            )
        )
        self.assertFalse(
            permission_allowed({"name": "mcp_other_get_me"}, work, "remote-config")
        )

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
        self.assertEqual(len(result["results"]), 24)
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
            output = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "evals/execution/mock_server.py"),
                    str(root / "server.json"),
                    str(root / "calls.jsonl"),
                ],
                input="\n".join(map(json.dumps, requests)) + "\n",
                capture_output=True,
                text=True,
                check=True,
            )
            responses = [json.loads(line) for line in output.stdout.splitlines()]
            self.assertEqual([r["id"] for r in responses], [1, 2])
            self.assertTrue(responses[-1]["result"]["isError"])
            self.assertEqual(
                json.loads((root / "calls.jsonl").read_text())["arguments"][
                    "review_id"
                ],
                "wrong",
            )


if __name__ == "__main__":
    unittest.main()
