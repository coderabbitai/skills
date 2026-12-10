"""Evidence must fail closed when its subjects, sources or CLI output change."""

import copy
from contextlib import ExitStack
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.request import Request

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_config_contract.py"
SPEC = importlib.util.spec_from_file_location("check_config_contract", SCRIPT)
contract = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(contract)


class ConfigContractTests(unittest.TestCase):
    def test_redirect_is_rejected_before_a_request_to_an_unapproved_destination(self):
        handler = contract.Redirects()
        request = Request("https://developers.openai.com/codex/skills")
        for target in ("http://learn.chatgpt.com/docs/build-skills",
                       "https://127.0.0.1/private", "https://169.254.169.254/metadata",
                       "https://unapproved.example/docs", "file:///etc/passwd",
                       "https://user:password@learn.chatgpt.com/docs/build-skills",
                       "https://learn.chatgpt.com:8443/docs/build-skills"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                handler.redirect_request(request, None, 308, "redirect", {}, target)
        allowed = "https://learn.chatgpt.com/docs/build-skills"
        redirected = handler.redirect_request(request, None, 308, "redirect", {}, allowed)
        self.assertEqual(redirected.full_url, allowed)

    def test_record_rejects_changed_guidance_source_and_command_output(self):
        subjects = {"SKILL.md": "original"}
        sources = [{"url": "https://example.test", "excerpt": "guidance", "sha256": "old"}]
        transcript = [{"exit_code": 0, "stdout": "actual output"}]
        record = {"cli_version": contract.VERSION, "subjects": subjects,
                  "public_sources": sources, "cli_transcript": transcript}
        fresh = copy.deepcopy(sources)
        fresh[0]["sha256"] = "dynamic markup changed"
        contract.verify_record(record, subjects, fresh, transcript)
        for field, value in [("subjects", {"SKILL.md": "modified"}),
                             ("public_sources", [{"url": "https://example.test", "excerpt": "different"}]),
                             ("cli_transcript", [{"exit_code": 0, "stdout": "invented"}]),
                             ("cli_version", "different")]:
            with self.subTest(field=field):
                changed = copy.deepcopy(record)
                changed[field] = value
                with self.assertRaises(ValueError):
                    contract.verify_record(changed, subjects, fresh, transcript)

    def test_script_contents_are_not_document_evidence(self):
        parser = contract.VisibleText()
        parser.feed('<script>required assertion</script><style>hidden</style><p>Visible <b>guidance</b>.</p>')
        self.assertEqual(parser.parts, ["Visible ", "guidance", "."])

    def test_normalization_preserves_hashes_and_only_scrubs_fixture_variation(self):
        output = '\x1b[32m{"repositoryRoot":"/tmp/fixture/repo","baseHash":"123","recoveryPath":"/tmp/fixture/repo/.coderabbit-recovery-aBc12/.coderabbit.yaml"}\x1b[0m\n'
        expected = '{"repositoryRoot":"<fixture>/repo","baseHash":"123","recoveryPath":"<fixture>/repo/.coderabbit-recovery-<id>/.coderabbit.yaml"}'
        self.assertEqual(contract.normalized_output(output, Path("/tmp/fixture")), expected)


class CandidateEvidenceTests(unittest.TestCase):
    def setUp(self):
        stack = ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.cli = root / "coderabbit"
        self.cli.touch()
        self.record = root / "committed.json"
        self.candidate = root / "candidate.json"
        self.original = json.dumps({"cli_version": "0.9.7", "subjects": {},
                                    "public_sources": [], "cli_transcript": []})
        self.record.write_text(self.original)
        stack.enter_context(patch.object(contract, "RECORD", self.record))
        stack.enter_context(patch.object(contract, "SUBJECTS", []))
        stack.enter_context(patch.object(contract, "SOURCES", []))
        self.observed = [{"command": ["coderabbit", "--version"],
                          "exit_code": 0, "stdout": contract.VERSION}]
        self.probe = stack.enter_context(patch.object(contract, "probe",
                                                     return_value=self.observed))

    def run_candidate(self, target=None):
        with patch("sys.argv", [str(SCRIPT), "--cli", str(self.cli),
                                "--candidate", str(target or self.candidate)]):
            contract.main()

    def test_candidate_is_retained_but_does_not_make_stale_evidence_pass(self):
        with self.assertRaisesRegex(ValueError, "Recorded CLI version"):
            self.run_candidate()
        observed = json.loads(self.candidate.read_text())
        self.assertEqual(observed["cli_version"], contract.VERSION)
        self.assertEqual(observed["cli_transcript"], self.observed)
        self.assertEqual(self.record.read_text(), self.original)

    def test_failed_probe_does_not_write_candidate_or_change_record(self):
        self.probe.side_effect = ValueError("CLI behavior changed")
        with self.assertRaisesRegex(ValueError, "CLI behavior changed"):
            self.run_candidate()
        self.assertFalse(self.candidate.exists())
        self.assertEqual(self.record.read_text(), self.original)

    def test_candidate_cannot_overwrite_record_through_path_or_links(self):
        symlink = self.record.parent / "symlink.json"
        symlink.symlink_to(self.record)
        hardlink = self.record.parent / "hardlink.json"
        os.link(self.record, hardlink)
        for target in (self.record, symlink, hardlink):
            with self.subTest(target=target), self.assertRaisesRegex(
                    ValueError, "must not overwrite"):
                self.run_candidate(target)
            self.assertEqual(self.record.read_text(), self.original)
        self.probe.assert_not_called()


if __name__ == "__main__":
    unittest.main()
