import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]


class HostedClientTests(unittest.TestCase):
    def test_t3code_declares_only_the_public_server_url(self):
        snippet = json.loads((ROOT / 'packaging/hosted-clients/t3code.json').read_text())
        self.assertEqual(snippet, {
            'mcpServers': {'coderabbit': {'url': 'https://mcp.coderabbit.ai/'}},
        })

    def test_mastracode_requests_the_same_permissions_as_the_plugin(self):
        snippet = json.loads((ROOT / 'packaging/hosted-clients/mastracode.json').read_text())
        plugin = json.loads((ROOT / '.claude-plugin/plugin.json').read_text())
        scopes = plugin['mcpServers']['coderabbit']['oauth']['scopes'].split()
        self.assertEqual(snippet, {
            'mcpServers': {
                'coderabbit': {
                    'url': 'https://mcp.coderabbit.ai/',
                    'oauth': {'scopes': scopes},
                },
            },
        })
