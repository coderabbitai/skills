import json
from pathlib import Path
import unittest


class OrcaPluginTests(unittest.TestCase):
    def test_plugin_only_contributes_the_hosted_server(self):
        root = Path(__file__).resolve().parents[2]
        manifest = json.loads((root / 'orca-plugin.json').read_text())
        self.assertEqual(manifest['manifestVersion'], 2)
        self.assertEqual(manifest['execution'], 'declarative')
        self.assertNotIn('main', manifest)
        self.assertFalse(manifest.get('capabilities'))
        self.assertEqual(manifest['contributes'], {
            'mcpServers': [{'name': 'coderabbit', 'url': 'https://mcp.coderabbit.ai/'}],
        })
        self.assertTrue((root / manifest['icon']).is_file())
