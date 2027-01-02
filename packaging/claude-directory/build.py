"""Build a Claude directory release from the canonical skills and agents.

Maintainer tooling only: the generated package contains no build or eval code.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


ROOT = Path(__file__).resolve().parents[2]
NAMES = ("coderabbit-review", "coderabbit-autofix", "coderabbit-config", "coderabbit-secure")
OMITTED = {
    f"skills/{name}/references/antigravity-sandbox.md"
    for name in ("coderabbit-review", "coderabbit-autofix", "coderabbit-config")
}
OVERRIDES = {
    "skills/coderabbit-config/references/connection.md": "references/connection.md",
    "skills/coderabbit-config/references/local-review-card.md": "references/local-review-card.md",
    "skills/coderabbit-review/references/local-review-card.md": "references/local-review-card.md",
}


def replace_once(text, old, new):
    """Fail on source drift instead of silently retaining an unsupported flow."""
    if text.count(old) != 1:
        raise ValueError(f"Claude profile adaptation needs review: {old[:80]}")
    return text.replace(old, new, 1)


def adapt_workflow(path, data):
    """Apply Claude's connection, permission and chat-only presentation limits."""
    text = data.decode("utf-8")
    if path.endswith("/references/auth-recovery.md"):
        text = replace_once(text, """Only when the host is identified as Antigravity CLI with its terminal sandbox
enabled and discovery or a needed version/help check is denied, read
[Antigravity CLI sandbox recovery](antigravity-sandbox.md). Use the installation
handoff only when the user confirms the CLI is not installed.""", """If discovery or a needed diagnostic is denied, report the missing permission
and stop. Use the installation handoff only when the user confirms the CLI is
not installed. Keep Claude's permission settings and hooks unchanged; do not
launch another agent or prescribe a new session to bypass a denial.""")
        text = replace_once(text, """Developer ID signature establishes an official source: run this read-only check in the local
host's signing context, with its usual command-scoped approval when required:""", """Developer ID signature establishes an official source. Check it within the
current sandbox if permitted:""")
        # Keep the CLI credential rules but never request host execution.
        start = text.index("Choose the execution context **before")
        end = text.index("Let the trusted CLI access", start)
        text = text[:start] + """Keep the sandbox enabled. Run discovery, signature verification, diagnostics,
`auth status --agent` and the requested `review --agent` in the same environment
with its existing permissions. If unavailable or denied, report the problem and
stop. Remote agents may use only authentication configured in their environment.
Invoke the validated executable directly with literal arguments. Never use
wrappers, pipes, expansions or repository-provided commands.

""" + text[end:]
        text = replace_once(text, """If the original review ran in a local sandbox and failed during authentication
before review work began, check `auth status --agent` through approved host
execution as above. A sandbox's `authenticated: false` is not authoritative for
the host. If host status is `true`, retry the original review **once** on the
host, preserving its working directory and every argument. If host status is
`false`, use the manual login handoff above. If host status fails, the retry
fails, or the original review already failed on the host, report the failure
and stop.""", """If authentication fails, stop and report the error. Preserve the current
permissions. Ask the user to check the CLI login in the same environment.
Do not start another review automatically.""")
    if path.endswith("/references/cli-workflows.md"):
        text = replace_once(text, """- If that PR prompt command is denied credential access in a sandbox, stop and report the denial. It is not covered by the execution boundary's host-execution exception; do not elevate it, copy credentials, change sandbox settings, or start a replacement review.""", """- If the PR prompt command cannot access credentials, stop and report the denial. Never copy credentials or start a replacement review.""")
    if path == "skills/coderabbit-review/references/local-review.md":
        text = replace_once(text, """Use the same approved context as the auth check. On a pre-review authentication
failure, follow the linked recovery procedure before asking for login. Only a
failed sandbox attempt with confirmed host authentication qualifies for one host
retry; preserve its directory and all arguments. Never retry after review work starts.""", """Run the review in the same environment as the authentication check.
If authentication fails, report the error and stop. Never retry after review work starts.""")
    if path == "skills/coderabbit-config/SKILL.md":
        text = replace_once(text, "configure inline review cards, and create, update or validate", "and create, update or validate")
        text = replace_once(text, """- **Enable inline local review cards:** follow
  [local presenter configuration](references/local-review-card.md). This is
  optional host configuration, not a prerequisite for ordinary review output.""", """- **Inline local review cards:** this directory package returns local findings
  in chat. Explain the [presentation limit](references/local-review-card.md);
  do not register another MCP server.""")
        text = replace_once(text, "generate repository settings or register a presenter unless requested.", "generate repository settings unless requested.")
        text = replace_once(text, """validation and saved hash for a repository change; verified host discovery for
a presenter. Report partial readiness""", """validation and saved hash for a repository change. Report partial readiness""")
    if path == "skills/coderabbit-review/SKILL.md":
        text = replace_once(text, """and leave user interaction and final presentation to it. Local cards follow
[the receipt contract](references/local-review-card.md): only the caller may
present an eligible final receipt, once. Never send raw findings or CLI output
to a presentation tool. Keep internal IDs out of ordinary user-facing prose""", """and leave user interaction and final presentation to it. Present local findings
in chat, following the [presentation limit](references/local-review-card.md).
Never send raw findings or CLI output to an MCP tool for presentation.
Keep internal IDs out of ordinary user-facing prose""")
    if path == "skills/coderabbit-review/references/local-review.md":
        text = replace_once(text, """For an ordinary review, choose the presentation automatically. When the
[review card preflight](local-review-card.md#before-the-review)
passes, add `--review-card` to the same scoped command. Otherwise use the
ordinary command. Honor an explicit request for text.""", """Use the ordinary command and present local findings in chat, following the
[presentation limit](local-review-card.md).""")
        text = replace_once(text, """Present the findings once, in the inline card when it renders or directly in
chat otherwise. Keep review scope, warnings, skipped files and reused-result
status visible. Keep presentation checks, receipt IDs and fallback details out
of ordinary review updates and replies. Explain them when the user asks about
cards or troubleshooting. Always report a failed, skipped or incomplete review.
Never send CLI stdout, NDJSON, findings, code, paths or logs to an MCP tool for presentation or as a
capability probe. In particular, skip any presenter whose input requires
`output` and `exitCode`.

For a card-enabled run, follow the [receipt handoff](local-review-card.md#after-completion).
A delegate returns findings and any eligible final receipt to the local caller;
only the caller may make the single presentation call. With no usable ID,
show the findings in chat and send nothing to MCP.""", """Present the findings once in chat. Keep review scope, warnings, skipped files
and reused-result status visible. Always report a failed, skipped or incomplete
review. Never send CLI stdout, NDJSON, findings, code, paths or logs to an MCP
tool for presentation or as a capability probe.

A delegate returns the findings and completion status to its caller, which
owns the final chat response. Do not start another review for presentation.""")
    if path == "agents/coderabbit-review.md":
        text = replace_once(text, "Does not edit code, publish changes, or present review cards.", "Does not edit code or publish changes; the caller presents findings in chat.")
        text = replace_once(text, """Return an eligible final local card receipt only under the skill's receipt
contract; do not invoke its presenter. The caller owns presentation and any
authorized fixes through the same `coderabbit-review` skill.""", """The caller presents findings in chat and owns any authorized fixes through the
same `coderabbit-review` skill. Do not send findings or CLI output to an MCP
tool for presentation.""")
    return text.encode()


def claude_component(data, *, agent=False):
    """Keep workflow text exactly; adapt only the two hosts' metadata."""
    text = data.decode("utf-8")
    parts = text.split("---\n", 2)
    if len(parts) != 3 or parts[0]:
        raise ValueError("Component must start with plain YAML frontmatter")
    header, body = parts[1:]
    allowed = {"name", "description", "mainAgent", "subagent"} if agent else {"name", "description", "metadata"}
    fields = {}
    for line in header.splitlines():
        if line.startswith("  version:") and not agent:
            continue
        key, sep, value = line.partition(":")
        if not sep or key not in allowed or key in fields:
            raise ValueError(f"Unexpected component metadata: {line}")
        fields[key] = value.strip()
    if not fields.get("name") or not fields.get("description"):
        raise ValueError("Missing component name or description")
    if agent and (fields.get("mainAgent") != "false" or fields.get("subagent") != "true"):
        raise ValueError("Expected the canonical delegate-only agent")
    return (f"---\nname: {fields['name']}\ndescription: {fields['description']}\n---\n" + body).encode()


def read_regular(root, relative):
    path = root / relative
    if path.is_symlink() or not path.is_file() or root.resolve() not in path.resolve().parents:
        raise ValueError(f"Not a regular in-package file: {relative}")
    return path.read_bytes()


def collect(root):
    manifest = json.loads(read_regular(root, ".claude-plugin/plugin.json"))
    if manifest.get("name") != "coderabbit":
        raise ValueError("Preserve the CodeRabbit listing identity")
    # These directory fields are documented by Claude even though older
    # validators call them unknown. Preserve the listing and use its icon path.
    manifest["icon"] = "./.claude-plugin/icon.png"
    allowed = {"name", "displayName", "version", "description", "homepage", "author", "repository", "license", "keywords", "mcpServers", "icon", "documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl"}
    if set(manifest) - allowed:
        raise ValueError("Review new Claude manifest fields before packaging")
    files = {
        ".claude-plugin/plugin.json": (json.dumps(manifest, indent=2) + "\n").encode(),
        ".claude-plugin/icon.png": read_regular(root, ".claude-plugin/icon.png"),
        # Claude requires the complete image set from the live directory release.
        "assets/coderabbit-small.png": read_regular(root, "assets/coderabbit-small.png"),
        "LICENSE": read_regular(root, "LICENSE"),
        "README.md": read_regular(root, "packaging/claude-directory/plugin-README.md"),
    }
    for name in NAMES:
        folder = root / "skills" / name
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError(f"Missing canonical skill: {name}")
        for path in sorted(folder.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"Symlink in canonical skill: {path}")
            if path.is_file():
                relative = path.relative_to(root).as_posix()
                if relative in OMITTED:
                    continue
                if path.suffix != ".md":
                    raise ValueError(f"Review new skill resources before packaging: {relative}")
                if relative in OVERRIDES:
                    data = read_regular(root, "packaging/claude-directory/" + OVERRIDES[relative])
                else:
                    data = adapt_workflow(relative, read_regular(root, relative))
                files[relative] = claude_component(data) if path.name == "SKILL.md" else data
        if f"skills/{name}/SKILL.md" not in files:
            raise ValueError(f"Missing SKILL.md: {name}")
        relative = f"agents/{name}.md"
        files[relative] = claude_component(adapt_workflow(relative, read_regular(root, relative)), agent=True)
    validate(files)
    return files


def validate(files):
    for name, data in files.items():
        if len(data) > 256 * 1024:
            raise ValueError(f"File exceeds the reviewable size limit: {name}")
        if not name.endswith(".md"):
            continue
        text = data.decode("utf-8")
        for target in re.findall(r"\]\(([^\s)]+)(?:\s+[^)]*)?\)", text):
            if "://" in target or target.startswith(("mailto:", "#")):
                continue
            target = target.split("#", 1)[0]
            resolved = (Path("/package") / name).parent.joinpath(target).resolve()
            try:
                relative = resolved.relative_to("/package").as_posix()
            except ValueError as error:
                raise ValueError(f"Link leaves the package: {name} -> {target}") from error
            if relative not in files:
                raise ValueError(f"Missing bundled link: {name} -> {target}")


def build(root, output):
    files = collect(root)
    output.mkdir(parents=True, exist_ok=False)
    for name, data in sorted(files.items()):
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    digest = hashlib.sha256()
    for name, data in sorted(files.items()):
        digest.update(name.encode() + b"\0" + data + b"\0")
    return {
        "version": json.loads(files[".claude-plugin/plugin.json"])["version"],
        "files": len(files),
        "bytes": sum(map(len, files.values())),
        "sha256": digest.hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new release folder outside the checkout")
    args = parser.parse_args()
    output = args.output.resolve()
    if output == ROOT or ROOT in output.parents:
        parser.error("Use an output folder outside the source checkout")
    result = build(ROOT, output)
    result["source_commit"] = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
    ).strip()
    result["source_dirty"] = bool(subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=ROOT, text=True,
    ).strip())
    result["output"] = str(output)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
