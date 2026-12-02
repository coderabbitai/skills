"""The directory artifact must preserve behavior and exclude maintainer tooling."""

import importlib.util
import json
from pathlib import Path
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
                    self.assertEqual(data.split(b"---\n", 2)[2], source.split(b"---\n", 2)[2])
                    header = data.split(b"---\n", 2)[1]
                    self.assertEqual(len(header.splitlines()), 2)
                    self.assertTrue(header.startswith(b"name: "))
                    self.assertIn(b"\ndescription: ", header)
                else:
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

    def test_only_installable_files_are_shipped(self):
        files = builder.collect(ROOT)
        for path in files:
            self.assertTrue(
                path in {"README.md", "LICENSE", ".claude-plugin/plugin.json", ".claude-plugin/icon.png"}
                or path.startswith(("skills/", "agents/")), path,
            )
        self.assertFalse(any(Path(p).suffix in {".py", ".sh", ".yaml", ".yml"} for p in files))
        self.assertNotIn("skills/index.json", files)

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
