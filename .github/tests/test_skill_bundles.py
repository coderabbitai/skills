"""Verify standalone skill installs and shared-reference maintenance."""

import importlib.util
import json
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('sync_refs', ROOT / '.github/scripts/sync_skill_references.py')
sync_refs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync_refs)


class StandaloneSkillTests(unittest.TestCase):
    def test_recursive_discovery_finds_only_catalog_skills(self):
        # A request for an unknown name can trigger a full-depth installer search.
        catalog = json.loads((ROOT / 'skills/index.json').read_text())
        expected = {f"skills/{skill['name']}/SKILL.md" for skill in catalog['skills']}
        files = subprocess.check_output(
            ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
            cwd=ROOT, text=True,
        ).split('\0')
        manifests = {
            p for p in files if Path(p).name.lower() == 'skill.md' and (ROOT / p).is_file()
        }
        self.assertEqual(manifests, expected)

    def test_antigravity_recovery_preserves_mode_and_policy_and_only_grants_cli_read(self):
        for skill in ('coderabbit-review', 'coderabbit-autofix', 'coderabbit-config'):
            with self.subTest(skill=skill):
                guide = (ROOT / 'skills' / skill / 'references/antigravity-sandbox.md').read_text()
                commands = re.findall(r'```sh\n(.*?)\n```', guide, re.DOTALL)
                self.assertEqual(len(commands), 1)
                args = shlex.split(commands[0].replace('\\\n', ''))
                self.assertEqual(len(args), 6)
                self.assertEqual(args[:3], ['agy', '--sandbox', '--settings'])
                self.assertEqual(json.loads(args[3]), {
                    'agentMode': '<confirmed-mode>',
                    'toolPermission': '<confirmed-policy>',
                    'permissions': {'allow': ['read_file(/absolute/path/to/coderabbit)']},
                })
                self.assertEqual(args[4], '--prompt-interactive')
                self.assertNotIn('proceed-in-sandbox', guide)

    def test_each_agent_resolves_its_matching_canonical_skill(self):
        skills = {p.parent.name for p in (ROOT / 'skills').glob('*/SKILL.md')}
        agents = {p.stem: p for p in (ROOT / 'agents').glob('*.md')}
        self.assertEqual(set(agents), skills)
        for name, path in agents.items():
            with self.subTest(agent=name):
                self.assertRegex(path.read_text(), rf'(?m)^name: {re.escape(name)}$')
                targets = [(path.parent / link).resolve() for link in re.findall(r'\]\(([^)]+/SKILL.md)\)', path.read_text())]
                self.assertEqual(targets, [(ROOT / 'skills' / name / 'SKILL.md').resolve()])
                self.assertTrue(targets[0].is_file())

    def test_each_skill_can_resolve_its_references_when_installed_alone(self):
        for skill in (ROOT / 'skills').glob('*/SKILL.md'):
            with self.subTest(skill=skill.parent.name), tempfile.TemporaryDirectory() as directory:
                installed = Path(directory).resolve() / skill.parent.name
                shutil.copytree(skill.parent, installed)
                for page in installed.rglob('*.md'):
                    for link in re.findall(r'\]\(([^)]+)\)', page.read_text()):
                        if '://' in link or link.startswith('#'):
                            continue
                        target = (page.parent / link.split('#')[0]).resolve()
                        self.assertTrue(target.is_relative_to(installed), (page, link))
                        self.assertTrue(target.is_file(), (page, link))

    def test_checked_in_references_are_current(self):
        self.assertEqual(sync_refs.sync(ROOT, check=True), [])

    def test_check_detects_drift_without_overwriting_and_sync_repairs_it(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(ROOT / sync_refs.SOURCE, root / sync_refs.SOURCE)
            sync_refs.sync(root)
            target = root / 'skills/coderabbit-autofix/references/fixes.md'
            target.write_text('stale')
            missing = root / 'skills/coderabbit-config/references/auth-recovery.md'
            missing.unlink()
            self.assertEqual(set(sync_refs.sync(root, check=True)), {
                str(target.relative_to(root)), str(missing.relative_to(root)),
            })
            self.assertEqual(target.read_text(), 'stale')
            self.assertFalse(missing.exists())
            sync_refs.sync(root)
            self.assertEqual(sync_refs.sync(root, check=True), [])
            self.assertEqual(target.read_bytes(), (root / sync_refs.SOURCE / 'fixes.md').read_bytes())


if __name__ == '__main__':
    unittest.main()
