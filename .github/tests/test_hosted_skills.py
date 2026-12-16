"""Validate the release inputs for hosted Skills over MCP."""

import hashlib
import json
from pathlib import Path
import re
import unittest


HOSTED = Path(__file__).resolve().parents[2] / 'hosted'
APPROVED_READS = {
    'get_pull_request',
    'get_pull_request_review_status',
    'get_pull_request_review_summary',
    'list_pull_request_review_comments',
    'list_pull_request_review_findings',
    'list_pull_request_review_thread_comments',
    'list_repositories',
}


class HostedSkillTests(unittest.TestCase):
    def test_manifest_covers_only_reviewed_files_and_reads(self):
        manifest = HOSTED / 'manifest.json'
        self.assertFalse(HOSTED.is_symlink())
        self.assertFalse(manifest.is_symlink())
        entries = json.loads(manifest.read_bytes())['skills']
        self.assertTrue(entries)
        names = [entry['name'] for entry in entries]
        self.assertCountEqual([p.name for p in HOSTED.iterdir()], ['manifest.json', *names])
        for entry in entries:
            name = entry['name']
            with self.subTest(skill=name):
                self.assertRegex(name, r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
                self.assertLessEqual(len(name), 64)
                directory = HOSTED / name
                self.assertFalse(directory.is_symlink())
                # A new resource requires explicit review of its path and type.
                path = directory / 'SKILL.md'
                self.assertEqual(list(directory.iterdir()), [path])
                self.assertFalse(path.is_symlink())
                data = path.read_bytes()
                self.assertEqual(entry['resources'], [{
                    'uri': f'skill://{name}/SKILL.md',
                    'size': len(data),
                    'digest': 'sha256:' + hashlib.sha256(data).hexdigest(),
                }])

                front, _, body = data.decode('utf-8').partition('\n---\n')
                description = entry['description']
                self.assertTrue(description.strip())
                self.assertLessEqual(len(description), 1024)
                self.assertEqual(description.splitlines(), [description])
                self.assertEqual(front, f'---\nname: {name}\ndescription: {description}')
                self.assertTrue(body.strip())

                tools = entry['requiredTools'] + entry['optionalTools']
                self.assertEqual(entry['requiredTools'], ['get_pull_request'])
                self.assertLessEqual(set(tools), APPROVED_READS)
                reads = set(re.findall(r'`((?:get|list)_[a-z0-9_]+)`', body))
                self.assertCountEqual(tools, reads)
