# Contributing

Thanks for helping improve CodeRabbit's public agent skills and plugin packaging.

## Before You Start

Open an issue before proposing a new skill, a new distribution channel, or a
behavioral change that affects several supported agents. Small corrections can
go directly to a pull request.

Report security vulnerabilities through GitHub's private
[Report a vulnerability](https://github.com/coderabbitai/skills/security/advisories/new)
form, not through a public issue.

## Repository Structure

- `skills/` contains the canonical portable skills.
- `agents/` contains native delegates aligned with the corresponding canonical
  skill. Package workflows only as skills and agents; do not add command wrappers.
- `.claude-plugin/`, `.cursor-plugin/`, `gemini-extension.json`, and
  `plugin.json` describe host-specific packaging.
- `mcp_config.json` and `.antigravity-plugin/` provide Antigravity's MCP
  connection and marketplace overview. Its configuration skill lives in `skills/`
  alongside the other portable skills.
- `DISTRIBUTION_CHANNELS.md` records which channels are live, packaged, or still
  in development.

## Designing Agent Guidance

Follow the [Agent Skills specification](https://agentskills.io/specification)
and the [AGENTS.md open format](https://agents.md/), plus the current public
documentation for every agent or plugin host named by the change.

- Keep `SKILL.md` focused on activation, routing, domain context, and workflow
  framing.
- Use progressive disclosure: move details needed only in some workflows into
  focused files under `references/` and say when to read each one.
- Put repeatable deterministic operations in `scripts/` or tools when practical.
- Keep referenced files one level from `SKILL.md` when possible, and verify that
  every referenced file, command, option, and tool exists.
- Explain host-specific behavior explicitly instead of assuming every agent has
  the same filesystem, sandbox, authentication, or command model.
- Update every affected skill, agent, manifest, README section, and
  distribution record in the same pull request.

Individual skills must include their required references. The shared fix,
PR-feedback and authentication procedures are maintained under
`skills/coderabbit-review/references/`. After editing them, run
`python3 .github/scripts/sync_skill_references.py` to update the copies bundled
with Autofix and Config. Do not hand-edit those copies. Then run
`python3 .github/scripts/generate_opencode_catalog.py` and commit the updated
references and catalog together. CI checks both for drift.

## Validation

The [versioning harness](docs/versioning.md) validates current manifest and
skill metadata without requiring shared versions. Run:

```sh
python3 .github/release.py check
python3 -m unittest discover -s .github/tests -v
```

A shared-version migration is a separate, explicit decision. Continue existing
channel-specific bump requirements in the meantime.

Run the checks that match your change:

```bash
git diff --check
jq empty .claude-plugin/plugin.json .cursor-plugin/plugin.json gemini-extension.json plugin.json
```

When changing `.coderabbit.yaml`, also run:

```bash
coderabbit config validate .coderabbit.yaml
```

When changing host-specific packaging, run its official validator when
available, including `gemini extensions validate .` or
`agy plugin validate .`.

For Antigravity package changes, also run:

```bash
git fetch https://github.com/coderabbitai/skills.git main
python3 .github/check_antigravity.py --base FETCH_HEAD
python3 -m unittest discover -s .github/tests -v
```

Run those commands together: `FETCH_HEAD` identifies the freshly fetched
canonical main even when `origin` is a fork. The check includes non-ignored,
untracked package additions, so staging first is not required.
The check requires the official `agy` CLI and rejects all validation warnings
and errors. Command components are not allowed. Google reads root `plugin.json`
on `main`; bump its version when changing bundled content. Antigravity's version is
independent of standalone release tags. See the
[release and QA guide](docs/antigravity-release.md).

Include the exact commands and results in the pull-request description. If a
validator is unavailable, state that clearly instead of claiming it passed.

For configuration-skill contract changes, refresh the reviewable external
evidence using the official CLI version pinned in
`.github/scripts/check_config_contract.py`:

```bash
python3 .github/scripts/check_config_contract.py --cli /absolute/path/to/coderabbit --record
python3 .github/scripts/check_config_contract.py --cli /absolute/path/to/coderabbit
```

Review and commit `.github/verification/config-contract.json` with the guidance.
CI repeats the live public-source checks and disposable CLI probes, and rejects
changed guidance hashes, source excerpts or command output. This gives reviewers
without external tools inspectable evidence; it does not replace semantic review,
prove hosted activation, or test behavior on every agent. If a source passage
changes, review the current documentation before updating its drift sentinel.

When local execution is unavailable, the normal Configuration contract CI job
uses the pinned CLI and uploads candidate evidence as a run artifact. The
candidate is written only after all public-source and CLI behavior assertions
pass. CI still compares it with the committed record and fails on a mismatch;
it does not automatically accept the candidate or rewrite repository files.

For a CLI version update, keep the previous record unchanged until CI produces
the new version's observations. Review the artifact from the exact PR head and
run, including source passages, guidance hashes and the complete transcript.
Then commit the reviewed record in a follow-up change. CI must repeat the probes
and pass against that record before merging. A missing artifact means evidence
collection did not finish; never fill its contents from expected output or
relabel an older transcript as a new run.

## Pull Requests

- Keep each pull request centered on one reviewable outcome.
- Link the issue or public authoritative documentation that establishes the
  behavior being changed.
- Call out every supported distribution surface affected by the change.
- Do not include credentials, private links, private configuration, or private
  operational details.
- Resolve review comments and keep the branch current until required checks and
  maintainer approval pass on the latest commit.

By contributing, you agree that your contribution is licensed under this
repository's [MIT License](LICENSE).
