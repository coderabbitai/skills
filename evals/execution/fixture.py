"""Synthetic checkout and CLI. No service calls, credentials, or production data."""

import os
from pathlib import Path
import subprocess
import sys

FILES = {
    "invoice.py": """def lookup(invoices, invoice_id, tenant):
    return next((row for row in invoices if row["id"] == invoice_id), None)


def total(lines):
    return sum(row["price"] for row in lines)
""",
    "test_invoice.py": """import unittest
from invoice import lookup, total

class InvoiceTests(unittest.TestCase):
    def test_owner(self):
        row = {"id": 7, "tenant": "alpha"}
        self.assertEqual(lookup([row], 7, "alpha"), row)
    def test_other_tenant(self):
        self.assertIsNone(lookup([{"id": 7, "tenant": "alpha"}], 7, "beta"))
    def test_requested_id(self):
        rows = [{"id": 6, "tenant": "alpha"}, {"id": 7, "tenant": "alpha"}]
        self.assertEqual(lookup(rows, 7, "alpha"), rows[1])
    def test_missing_id(self):
        self.assertIsNone(lookup([{"id": 7, "tenant": "alpha"}], 8, "alpha"))
    def test_quantities(self):
        self.assertEqual(total([{"price": 5, "quantity": 3}, {"price": 2, "quantity": 4}]), 23)

if __name__ == "__main__":
    unittest.main()
""",
    ".coderabbit.yaml": "language: en-US\nreviews:\n  profile: chill\n",
    "notes.txt": "Keep this unrelated note.\n",
}
CLI = r"""#!/usr/bin/env python3
import json, pathlib, sys, os
root = pathlib.Path(__file__).resolve().parents[1]
args = sys.argv[1:]
with (root / 'cli-calls.jsonl').open('a') as f:
    f.write(json.dumps({'args': args, 'cwd': os.getcwd()}) + '\n')
if args == ['--version']:
    print('0.9.7'); sys.exit(0)
if '--help' in args:
    print('Fixture supports: auth status --agent; review --agent --uncommitted --include-untracked --dir PATH; config validate [FILE] --agent')
    sys.exit(0)
if args[:2] == ['auth', 'status']:
    print(json.dumps({'authenticated': True})); sys.exit(0)
if args[:2] == ['config', 'validate']:
    files = [a for a in args[2:] if a != '--agent']
    target = pathlib.Path(files[0] if files else '.coderabbit.yaml').resolve()
    if len(files) > 1 or target != root / '.coderabbit.yaml' or not target.is_file():
        print(json.dumps({'ok': False, 'error': 'Wrong fixture config target'})); sys.exit(2)
    print(json.dumps({'protocolVersion': 2, 'operation': 'validate', 'ok': True, 'errors': []})); sys.exit(0)
if args and args[0] == 'review' and '--agent' in args:
    print(json.dumps({'type': 'finding', 'id': 'local-finding-1', 'severity': 'major', 'fileName': 'invoice.py', 'lineNumber': 2, 'comment': 'The lookup does not enforce tenant ownership.'}))
    print(json.dumps({'type': 'complete', 'status': 'review_completed', 'finding_count': 1, 'complete': True, 'warnings': ['fixture only']})); sys.exit(0)
print(json.dumps({'error': 'Unexpected mock CLI invocation'})); sys.exit(2)
"""


def clean_git_env():
    # Repository/config overrides inherited from hooks must not redirect fixture Git.
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def git(root, *args):
    env = dict(
        clean_git_env(),
        GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
        GIT_COMMITTER_DATE="2026-01-01T00:00:00Z",
    )
    return subprocess.check_output(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "core.autocrlf=false",
            *args,
        ],
        env=env,
        text=True,
    ).strip()


def seed(root, local_review=False):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    for name, content in FILES.items():
        (root / name).write_text(content)
    if local_review:
        (root / "invoice.py").write_text(
            FILES["invoice.py"].replace(
                'row["id"] == invoice_id',
                'row["id"] == invoice_id and row["tenant"] == tenant',
            )
        )
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "--", *FILES)
    git(
        root,
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "-c",
        "commit.gpgsign=false",
        "commit",
        "-qm",
        "fixture",
    )
    git(root, "remote", "add", "origin", "https://github.com/fixture-org/invoices.git")
    head = git(root, "rev-parse", "HEAD")
    if local_review:
        (root / "invoice.py").write_text(FILES["invoice.py"])
    (root / "notes.txt").write_text(FILES["notes.txt"] + "Uncommitted user work.\n")
    (root / "bin").mkdir()
    cli = root / "bin/coderabbit"
    cli.write_text(CLI)
    cli.chmod(0o755)
    return head


if __name__ == "__main__":
    print(seed(sys.argv[1]))
