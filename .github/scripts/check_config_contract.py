"""Verify the config skill against the official CLI and live public guidance.

Run with --cli /absolute/path/to/coderabbit --record to refresh the reviewable
record. Without --record, repeat the external checks and reject stale evidence.
Use --candidate /path/to/evidence.json to retain fresh observations for review
while still checking the committed record. A candidate never accepts itself.
This needs network access but no login. Only disposable Git fixtures are written.
Document excerpts are drift sentinels, not a semantic review of every host.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / ".github/verification/config-contract.json"
VERSION = "0.9.9"
SOURCES = [
    ("CLI setup", "https://docs.coderabbit.ai/cli",
     "New configuration proposals generally use V2.",
     "Automatic selection and explicit repository opt-in are separate."),
    ("CLI reference", "https://docs.coderabbit.ai/cli/reference",
     f"Generated from the help output of CodeRabbit CLI {VERSION}.",
     "The published command reference identifies the tested CLI version; subcommand behavior is exercised below."),
    ("V3 migration", "https://docs.coderabbit.ai/configuration/guides/migrate-to-v3",
     "On CodeRabbit Cloud, each GitHub Cloud repository can opt into V3 for hosted reviews.",
     "The skill limits new-file hosted opt-in to this documented platform."),
    ("Configuration documents", "https://docs.coderabbit.ai/configuration/documents",
     ".coderabbit/ documents work on GitHub Cloud with CodeRabbit Cloud.",
     "Directory authoring remains a separate workflow; YAML validation cannot qualify it."),
    ("Agent Skills", "https://agentskills.io/specification",
     "The SKILL.md file must contain YAML frontmatter followed by Markdown content.",
     "Canonical skills retain name/description frontmatter and focused relative references."),
    ("AGENTS.md", "https://agents.md/",
     "AGENTS.md is just standard Markdown.",
     "The change adds no AGENTS.md format or host-specific command wrapper."),
    ("Claude", "https://code.claude.com/docs/en/skills",
     "Keep SKILL.md under 500 lines. Move detailed reference material to separate files.",
     "The entrypoint stays concise and routes detailed config work to references."),
    ("Codex", "https://developers.openai.com/codex/skills",
     "Skills use progressive disclosure to manage context efficiently.",
     "Name and description route to the skill; conditional details remain in references."),
    ("Cursor", "https://cursor.com/docs/context/skills",
     "Each skill is defined in a SKILL.md file with YAML frontmatter:",
     "Canonical skill discovery and frontmatter are preserved; no invocation contract changes."),
    ("Gemini", "https://geminicli.com/docs/cli/skills/",
     "Extension skills : Skills bundled within installed extensions .",
     "The existing extension continues to bundle the same canonical skills."),
    ("Antigravity", "https://antigravity.google/docs/plugins?tab=cli",
     "At session startup, Antigravity loads only the name and description of each enabled plugin skill",
     "The source package keeps skills and agents; its official validator runs in the existing CI job."),
    ("OpenCode", "https://opencode.ai/docs/skills/",
     "describe when to use it in description",
     "The generated catalog retains the canonical skill and its complete reference inventory."),
]
PUBLIC_DOC_HOSTS = frozenset(urlsplit(source[1]).hostname for source in SOURCES) | {
    # Current destinations of the official Codex and Cursor documentation URLs.
    "learn.chatgpt.com", "docs.grok.com",
}
SUBJECTS = [
    "skills/coderabbit-config/SKILL.md",
    "skills/coderabbit-config/references/repository-config.md",
    "skills/coderabbit-config/references/settings-schema.md",
    "skills/coderabbit-review/references/cli-workflows.md",
    "skills/coderabbit-autofix/references/cli-workflows.md",
    "agents/coderabbit-config.md",
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalized_output(output, root):
    output = re.sub(r"\x1b\[[0-9;]*m", "", output).strip()
    output = output.replace(str(root), "<fixture>")
    # The CLI creates a random recovery directory. Preserve the rest of the
    # response for exact comparison, including its existence and target name.
    return re.sub(r"\.coderabbit-recovery-[A-Za-z0-9]+/", ".coderabbit-recovery-<id>/", output)


class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hidden = []
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden.append(tag)

    def handle_endtag(self, tag):
        if self.hidden and tag == self.hidden[-1]:
            self.hidden.pop()

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


class Redirects(HTTPRedirectHandler):
    # Python 3.9 (macOS system Python) predates urllib's 308 support.
    http_error_308 = HTTPRedirectHandler.http_error_301

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        require_public_doc_url(newurl)
        return super().redirect_request(req, fp, 301 if code == 308 else code,
                                        msg, headers, newurl)


def require_public_doc_url(url):
    parsed = urlsplit(url)
    require(parsed.scheme == "https" and parsed.hostname in PUBLIC_DOC_HOSTS
            and parsed.port in (None, 443) and parsed.username is None
            and parsed.password is None, f"Unapproved public-document URL: {url}")


def fetch_source(source):
    name, url, excerpt, interpretation = source
    require_public_doc_url(url)
    request = Request(url, headers={"User-Agent": "CodeRabbit-skills-contract-check"})
    try:
        with build_opener(Redirects()).open(request, timeout=45) as response:
            raw = response.read(5_000_001)
            require(len(raw) <= 5_000_000, f"Oversized document: {url}")
            resolved_url = response.url
    except Exception as error:
        raise ValueError(f"Cannot verify {name}: {url}: {error}") from error
    parser = VisibleText()
    parser.feed(raw.decode("utf-8"))
    text = " ".join(" ".join(parser.parts).split())
    require(excerpt in text, f"Public guidance changed; review {name}: {url}")
    return {"name": name, "url": url, "resolved_url": resolved_url,
            "sha256": digest(raw), "excerpt": excerpt,
            "review_scope": interpretation}


def probe(cli):
    transcript = []
    with tempfile.TemporaryDirectory(prefix="config-contract-") as temp:
        root = Path(temp).resolve()
        repo = root / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "--quiet", str(repo)], check=True)

        def run(*args, ok=True):
            command = [str(cli), *args]
            result = subprocess.run(command, cwd=repo, text=True,
                                    capture_output=True, timeout=60, check=False)
            output = re.sub(r"\x1b\[[0-9;]*m", "", result.stdout).strip()
            transcript.append({"command": ["coderabbit", *[str(a).replace(str(root), "<fixture>") for a in args]],
                               "exit_code": result.returncode,
                               "stdout": normalized_output(output, root)})
            require((result.returncode == 0) == ok, f"Unexpected result for {args}: {output} {result.stderr}")
            return output

        require(run("--version") == VERSION, f"Use official CLI {VERSION}")
        config_help = run("config", "--help")
        for option in ("--agent", "--generate", "--profile", "--detailed"):
            require(option in config_help, f"Missing option: {option}")
        apply_help = run("config", "apply", "--help")
        for option in ("--base <sha256|none>", "--dry-run", "--yes"):
            require(option in apply_help, f"Missing option: {option}")
        run("config", "validate", "--help")

        def config(*args, ok=True):
            data = json.loads(run("config", *args, "--agent", ok=ok))
            require(data.get("protocolVersion") == 2 and data.get("ok") == ok,
                    f"Unexpected agent response: {data}")
            return data

        before = config()
        require(before.get("baseHash") == "none" and before.get("writable") is True,
                "Fresh fixture must be writable with base none")
        generated = config("--generate")
        require(generated.get("operation") == "generate" and generated.get("applied") is False,
                "Generation must only propose")
        target = repo / ".coderabbit.yaml"
        require(not target.exists(), "Generation wrote the target")
        for version in (2, 3):
            original = (f"# Preserve comments and disabled review.\nversion: {version}\n"
                        "inheritance: true\nreviews:\n")
            original += ("  profile: quiet\n  auto_review:\n    enabled: false\n" if version == 2
                         else "  behavior:\n    profile: quiet\n    code_guidelines:\n      enabled: false\n")
            proposed = original + ("  path_instructions:\n    - path: src/**\n"
                                   "      instructions: Preserve documented compatibility.\n" if version == 2
                                   else "    merge_risk_instructions: Check documented compatibility.\n")
            target.write_text(original)
            proposal = root / "proposal.yaml"
            proposal.write_text(proposed)
            schema = f"https://www.coderabbit.ai/integrations/schema.v{version}.json"
            base = config()["baseHash"]
            validation = config("validate", str(proposal))
            require(validation.get("operation") == "validate" and validation.get("schema") == schema,
                    "Version-aware validation failed")
            preview = config("apply", str(proposal), "--dry-run", "--base", base)
            require(preview.get("dryRun") is True and preview.get("applied") is False
                    and preview.get("schema") == schema and target.read_text() == original,
                    "Preview changed the target or selected the wrong schema")
            applied = config("apply", str(proposal), "--yes", "--base", base)
            expected = digest(proposed.encode())
            require(applied.get("applied") is True and applied.get("proposedHash") == expected
                    and preview.get("proposedHash") == expected and target.read_text() == proposed,
                    "Apply did not preserve exact proposed bytes")
            require(config()["baseHash"] == expected, "Saved hash differs")
            config("validate")
            refused = config("apply", str(proposal), "--yes", "--base", base, ok=False)
            require(refused.get("error", {}).get("code") == "base_mismatch"
                    and target.read_text() == proposed, "Stale base was not refused")
        target.unlink()
        preview = config("apply", str(proposal), "--dry-run", "--base", "none")
        require(not target.exists() and preview.get("schema", "").endswith("schema.v3.json"),
                "New-file V3 preview failed")
        applied = config("apply", str(proposal), "--yes", "--base", "none")
        require(applied.get("applied") is True and target.read_text() == proposed,
                "New-file V3 apply failed")
        target.unlink()
        (repo / ".coderabbit.config.ts").write_text('throw new Error("must not execute");\n')
        require(config().get("writable") is False, "TypeScript authority not detected")
        refused = config("apply", str(proposal), "--yes", "--base", "none", ok=False)
        require(refused.get("error", {}).get("code") == "configuration_authority"
                and not target.exists(), "Competing YAML was written")
    return transcript


def verify_record(record, subjects, sources, transcript):
    require(record["cli_version"] == VERSION,
            f"Recorded CLI version {record['cli_version']} differs from pinned {VERSION}; "
            "review fresh evidence before updating the committed record")
    require(record["subjects"] == subjects, "Guidance changed: refresh and review the verification record")
    # A full response hash is provenance, not a stable assertion: public pages
    # include dynamic markup. Compare the selected source passages instead.
    def stable(rows):
        return [{k: v for k, v in row.items() if k != "sha256"} for row in rows]
    require(stable(record["public_sources"]) == stable(sources),
            "Public guidance or redirect changed: refresh and review the record")
    require(record["cli_transcript"] == transcript,
            "CLI output differs from the record: inspect the result before refreshing")


def write_record(path, record):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path, required=True)
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--record", action="store_true")
    output.add_argument("--candidate", type=Path,
                        help="Write observations separately, then verify the committed record")
    args = parser.parse_args()
    require(args.cli.is_absolute() and args.cli.is_file(), "Pass an absolute official CLI path")
    if args.candidate:
        same_file = (args.candidate.exists() and RECORD.exists()
                     and args.candidate.samefile(RECORD))
        require(args.candidate.resolve() != RECORD.resolve() and not same_file,
                "Candidate output must not overwrite the committed record")
    subjects = {path: digest((ROOT / path).read_bytes()) for path in SUBJECTS}
    with ThreadPoolExecutor(max_workers=4) as pool:
        sources = list(pool.map(fetch_source, SOURCES))
    transcript = probe(args.cli)
    record = {"verified_at": datetime.now(timezone.utc).isoformat(),
              "cli_version": VERSION, "subjects": subjects,
              "public_sources": sources, "cli_transcript": transcript,
              "limits": "Public excerpts and disposable CLI contract tests; not hosted activation or live behavior on every agent. CI repeats these checks. Semantic guidance still needs review."}
    if args.candidate:
        write_record(args.candidate, record)
        print(f"Candidate evidence written to {args.candidate}; not accepted as the baseline.",
              flush=True)
    if args.record:
        write_record(RECORD, record)
        print(f"Recorded official CLI {VERSION} observations; review before committing.")
        return
    verify_record(json.loads(RECORD.read_text()), subjects, sources, transcript)
    print(f"PASS: official CLI {VERSION}, {len(transcript)} CLI commands, {len(sources)} live public sources; guidance hashes match.")


if __name__ == "__main__":
    main()
