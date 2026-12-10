"""Exercise the native Factory artifact's connection and delegate boundaries."""

import importlib.util
import json
from pathlib import Path
import re
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('factory_builder', ROOT / 'packaging/factory/build.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)


class FactoryPackageTests(unittest.TestCase):
    def test_installed_layout_resolves_connection_and_canonical_delegates(self):
        with tempfile.TemporaryDirectory() as temp:
            marketplace = Path(temp) / 'coderabbit-skills'
            builder.build(ROOT, marketplace)
            catalog = json.loads((marketplace / '.factory-plugin/marketplace.json').read_text())
            plugin = marketplace / catalog['plugins'][0]['source']
            self.assertEqual(json.loads((plugin / '.factory-plugin/plugin.json').read_text())['name'], 'coderabbit')
            connection = json.loads((plugin / 'mcp.json').read_text())['mcpServers']['coderabbit']
            claude = json.loads((ROOT / '.claude-plugin/plugin.json').read_text())['mcpServers']['coderabbit']
            self.assertEqual(connection['url'], claude['url'])
            self.assertEqual(connection['oauth']['scopes'], claude['oauth']['scopes'].split())
            droids = list((plugin / 'droids').glob('*.md'))
            self.assertEqual({p.stem for p in droids}, {p.stem for p in (ROOT / 'agents').glob('*.md')})
            for droid in droids:
                paths = re.findall(r'\$\{DROID_PLUGIN_ROOT\}/(agents/[^`]+\.md)', droid.read_text())
                self.assertEqual(paths, [f'agents/{droid.name}'])
                agent = plugin / paths[0]
                self.assertEqual(agent.read_bytes(), (ROOT / paths[0]).read_bytes())
                for link in re.findall(r'\]\(([^)]+/SKILL.md)\)', agent.read_text()):
                    skill = (agent.parent / link).resolve()
                    self.assertTrue(skill.is_relative_to(plugin.resolve()))
                    self.assertEqual(skill.read_bytes(), (ROOT / skill.relative_to(plugin.resolve())).read_bytes())

    def test_build_does_not_overwrite_existing_output(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'existing'
            output.mkdir()
            sentinel = output / 'keep.txt'
            sentinel.write_text('user data')
            with self.assertRaises(FileExistsError):
                builder.build(ROOT, output)
            self.assertEqual(sentinel.read_text(), 'user data')

    def test_build_rejects_output_inside_checkout(self):
        output = ROOT / 'skills' / 'factory-output'
        with self.assertRaises(ValueError):
            builder.build(ROOT, output)
        self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
