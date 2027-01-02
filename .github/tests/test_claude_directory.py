"""The directory artifact must preserve behavior and exclude maintainer tooling."""

import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("claude_directory", ROOT / "packaging/claude-directory/build.py")
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)


class ClaudeDirectoryTests(unittest.TestCase):
    def test_complete_release_preserves_workflows_and_connection(self):
        files = builder.collect(ROOT)
        names = {"coderabbit-review", "coderabbit-autofix", "coderabbit-config", "coderabbit-secure"}
        self.assertEqual({Path(p).parent.name for p in files if p.endswith("/SKILL.md")}, names)
        self.assertEqual({Path(p).stem for p in files if p.startswith("agents/")}, names)
        for path, data in files.items():
            if path.startswith(("skills/", "agents/")):
                source = (ROOT / path).read_bytes()
                if path.endswith("/SKILL.md") or path.startswith("agents/"):
                    if path not in {"skills/coderabbit-config/SKILL.md", "skills/coderabbit-review/SKILL.md", "agents/coderabbit-review.md"}:
                        self.assertEqual(data.split(b"---\n", 2)[2], source.split(b"---\n", 2)[2])
                    header = data.split(b"---\n", 2)[1]
                    self.assertEqual(len(header.splitlines()), 2)
                    self.assertTrue(header.startswith(b"name: "))
                    self.assertIn(b"\ndescription: ", header)
                elif path not in builder.OVERRIDES and not path.endswith(("/references/auth-recovery.md", "/references/cli-workflows.md")) and path != "skills/coderabbit-review/references/local-review.md":
                    self.assertEqual(data, source)
        original = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())
        manifest = json.loads(files[".claude-plugin/plugin.json"])
        self.assertEqual(manifest["version"], original["version"])
        self.assertEqual(manifest["mcpServers"], original["mcpServers"])
        for key in ("documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"):
            self.assertEqual(manifest[key], original[key])
        self.assertEqual(manifest["name"], "coderabbit")
        self.assertFalse({"hooks", "commands", "settings"} & manifest.keys())
        self.assertEqual(manifest["icon"], "./.claude-plugin/icon.png")
        self.assertEqual(files[".claude-plugin/icon.png"], (ROOT / ".claude-plugin/icon.png").read_bytes())
        self.assertEqual(files["assets/coderabbit-small.png"], (ROOT / "assets/coderabbit-small.png").read_bytes())

    def test_only_installable_files_are_shipped(self):
        files = builder.collect(ROOT)
        for path in files:
            self.assertTrue(
                path in {"README.md", "LICENSE", ".claude-plugin/plugin.json", ".claude-plugin/icon.png",
                         "assets/coderabbit-small.png"}
                or path.startswith(("skills/", "agents/")), path,
            )
        self.assertFalse(any(Path(p).suffix in {".py", ".sh", ".yaml", ".yml"} for p in files))
        self.assertNotIn("skills/index.json", files)

    def test_directory_has_no_agent_relaunch_or_undeclared_mcp_setup(self):
        files = builder.collect(ROOT)
        manifest = json.loads(files[".claude-plugin/plugin.json"])
        declared = {server["url"].rstrip("/") for server in manifest["mcpServers"].values()}
        for path, data in files.items():
            self.assertFalse(path.endswith("antigravity-sandbox.md"), path)
            if not path.endswith(".md"):
                continue
            text = data.decode()
            for forbidden in ("proceed-in-sandbox", "agy --sandbox", "mcp add", "review-card-mcp"):
                self.assertNotIn(forbidden, text, path)
            for endpoint in re.findall(r"https://mcp\.[a-z.]+/?", text):
                self.assertIn(endpoint.rstrip("/"), declared, path)
        for name in ("coderabbit-review", "coderabbit-autofix", "coderabbit-config"):
            text = files[f"skills/{name}/references/auth-recovery.md"].decode()
            self.assertNotIn("antigravity-sandbox.md", text)
            # Origin checks, permission denial, credentials and bounded retries
            # must survive the host-specific recovery adaptation.
            for section in ("## Execution boundary", "## Confirmed missing CLI", "## Before review", "## Recover a sandbox auth failure"):
                self.assertIn(section, text)
            self.assertIn("If unavailable or denied,", text)
            self.assertIn("Never retry a review that is still running", text)

    def test_auth_adaptation_is_narrow_and_fails_on_source_drift(self):
        path = "skills/coderabbit-review/references/auth-recovery.md"
        source = (ROOT / path).read_bytes()
        adapted = builder.adapt_workflow(path, source)
        for begin, end in ((b"Let the trusted CLI access", b"If the original review ran"), (b"Never retry a review", None)):
            preserved = source[source.index(begin):source.index(end) if end else None]
            self.assertIn(preserved, adapted)
        for bundled_path, data in builder.collect(ROOT).items():
            if bundled_path.endswith(".md"):
                for forbidden in (b"require_escalated", b"host-execution exception", b"qualifies for one host", b"through approved host"):
                    self.assertNotIn(forbidden, data, bundled_path)
        with self.assertRaises(ValueError):
            builder.adapt_workflow(path, source.replace(b"Antigravity CLI with", b"Another host with"))

    def test_review_skill_and_agent_use_chat_without_card_instructions(self):
        files = builder.collect(ROOT)
        for path in ("skills/coderabbit-review/SKILL.md", "skills/coderabbit-review/references/local-review.md", "agents/coderabbit-review.md"):
            with self.subTest(path=path):
                text = files[path].decode()
                for forbidden in ("--review-card", "presenter", "receipt", "card-enabled", "card preflight"):
                    self.assertNotIn(forbidden, text, path)
                self.assertIn("in chat", text)
                self.assertIn("for presentation", text)
        local = files["skills/coderabbit-review/references/local-review.md"]
        source = (ROOT / "skills/coderabbit-review/references/local-review.md").read_bytes()
        for section, end in ((b"### 1. Check CLI and Authentication", b"### 2. Run Review"), (b"**Options:**", b"### 3. Present Results"), (b"### 4. Review Specific Changes", None)):
            original = source.split(section)[1]
            packaged = local.split(section)[1]
            self.assertEqual(packaged.split(end)[0] if end else packaged, original.split(end)[0] if end else original)
        self.assertIn(b"status: review_skipped", local)
        self.assertIn(b"fixes.md", local)
        self.assertIn(b"It must not edit,", files["agents/coderabbit-review.md"])

    def test_review_adaptations_fail_on_source_drift(self):
        for path, marker in (
            ("skills/coderabbit-review/SKILL.md", b"Local cards follow"),
            ("skills/coderabbit-review/references/local-review.md", b"For an ordinary review"),
            ("skills/coderabbit-review/references/local-review.md", b"For a card-enabled run"),
            ("agents/coderabbit-review.md", b"Return an eligible final local card receipt"),
        ):
            with self.subTest(path=path, marker=marker), self.assertRaises(ValueError):
                builder.adapt_workflow(path, (ROOT / path).read_bytes().replace(marker, b"Changed source"))

    def test_missing_or_outside_resource_link_fails(self):
        for target in ("missing.md", "../../outside.md"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                builder.validate({"README.md": f"[resource]({target})".encode()})

    def test_unknown_frontmatter_is_not_silently_dropped(self):
        for field in ("allowed-tools: Bash", "permissionMode: default", "model: sonnet"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                builder.claude_component(f"---\nname: x\ndescription: x\n{field}\n---\nbody\n".encode())

    def test_symlink_cannot_substitute_for_an_input(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "source.md").write_text("source")
            (root / "alias.md").symlink_to(root / "source.md")
            with self.assertRaises(ValueError):
                builder.read_regular(root, "alias.md")

    def test_reproducible_output_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            first, second = Path(temp) / "first", Path(temp) / "second"
            self.assertEqual(builder.build(ROOT, first), builder.build(ROOT, second))
            with self.assertRaises(FileExistsError):
                builder.build(ROOT, first)


if __name__ == "__main__":
    unittest.main()
