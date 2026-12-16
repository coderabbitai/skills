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
