# Claude directory release

The directory's existing `coderabbit` submission fixes the repository and plugin
folder. Its root package must therefore be a complete release tree. Build that
tree from the shared source and submit it on the dedicated
`codex/claude-directory-1.4.0` release branch. Do not merge the reduced release
tree into `main`; maintain skills, agents and evals on `main`.

Before building a release, check out the intended source commit and require
`git status --porcelain` to be empty. Commit or separate any local changes first;
the output must be reproducible from that exact recorded commit.

```sh
python3 packaging/claude-directory/build.py /tmp/coderabbit-claude-release
claude plugin validate /tmp/coderabbit-claude-release
```

The output must be a new folder outside this checkout. It contains the four
canonical skills with every bundled reference, four matching agents, the Claude
manifest and standard icon, a Claude-specific README, and the license. Skill and
agent bodies are unchanged. The builder strips portable version metadata and
Antigravity-only delegate fields from Claude frontmatter. The manifest preserves
the directory's documented icon, documentation, support, privacy and terms fields,
and points the icon at its standard location. Older validators can report those
supported listing fields as unknown; that compatibility notice is informational.
Do not remove listing metadata just to silence a validator that predates it.
The manifest's version is preserved: the corrected submission remains **1.4.0**.

Maintainer evals and fixture servers, CI/build scripts, historical pilot packages,
other host manifests and their assets are not runtime dependencies and are not
shipped. This is a distinct installable artifact, not an archive filter or hidden
runtime download. Every installed instruction and resource is available for
directory inspection. The full source and tests remain public on `main`.

Check the build report before publishing: `source_commit` must be the intended
commit and `source_dirty` must be `false`. A dirty build is only a local preview;
stop and rebuild from a clean checkout rather than submitting it.

Publish the generated tree as an ordinary commit on the release branch with the
source commit and output digest in the commit message. Preserve the existing
listing and repository-root path; change only its tracked ref to that branch.
Keep auto-publish off while validating, inspect the exact commit's report, then
use the normal review/publication flow. A passing local validator is not directory
approval. A reviewer hold cannot be cleared by changing local state.

The package README discloses local edits, remote writes, paid scans, schedule and
learning deletion, ticket delivery, and separately authorized broader server tools.
It also describes OAuth, data destinations and the distinction between a preview
and a remote write. Keep those disclosures aligned with the hosted server.

Relevant requirements: [directory checklist](https://claude.com/docs/plugins/pre-submission-checklist)
and [updating a submission](https://claude.com/docs/plugins/submit).
