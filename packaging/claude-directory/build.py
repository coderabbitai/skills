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
LISTING_LINKS = ("icon", "documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl")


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
    # Directory links are presented in the README. The icon is auto-discovered
    # at its standard location, without treating its path as executable config.
    for key in LISTING_LINKS:
        manifest.pop(key, None)
    allowed = {"name", "displayName", "version", "description", "homepage", "author", "repository", "license", "keywords", "mcpServers"}
    if set(manifest) - allowed:
        raise ValueError("Review new Claude manifest fields before packaging")
    files = {
        ".claude-plugin/plugin.json": (json.dumps(manifest, indent=2) + "\n").encode(),
        ".claude-plugin/icon.png": read_regular(root, ".claude-plugin/icon.png"),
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
                if path.suffix != ".md":
                    raise ValueError(f"Review new skill resources before packaging: {relative}")
                data = read_regular(root, relative)
                files[relative] = claude_component(data) if path.name == "SKILL.md" else data
        if f"skills/{name}/SKILL.md" not in files:
            raise ValueError(f"Missing SKILL.md: {name}")
        relative = f"agents/{name}.md"
        files[relative] = claude_component(read_regular(root, relative), agent=True)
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
