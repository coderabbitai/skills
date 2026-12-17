import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class JunieMarketplaceTests(unittest.TestCase):
    def test_catalog_references_the_canonical_plugin_without_overrides(self):
        catalog = json.loads((ROOT / 'packaging/junie/marketplace.json').read_text())
        plugin = json.loads((ROOT / '.claude-plugin/plugin.json').read_text())

        self.assertEqual(catalog['name'], 'coderabbit')
        self.assertTrue(catalog['description'].strip())
        self.assertEqual(len(catalog['plugins']), 1)
        entry = catalog['plugins'][0]
        self.assertEqual(entry['name'], plugin['name'])
        self.assertEqual(entry['source'], {
            'source': 'github',
            'repo': 'coderabbitai/skills',
            'ref': 'main',
        })
        self.assertLessEqual(set(entry), {'name', 'source', 'description'})
