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

The output must be a new folder outside this checkout. It contains the five
canonical skills, their Claude-compatible references, five matching agents, the
Claude manifest and standard icon, a Claude-specific README, and the license.
Review, fix, configuration, security and Cloud procedures stay shared.
Claude connection and local presentation limits are adapted as described below.
The builder strips portable version metadata and
Antigravity-only delegate fields from Claude frontmatter. The manifest preserves
the directory's documented icon, documentation, support, privacy and terms fields,
and points the icon at its standard location. Older validators can report those
supported listing fields as unknown; that compatibility notice is informational.
Do not remove listing metadata just to silence a validator that predates it.
The builder preserves the source manifest version. The previously submitted
**1.4.0** artifact predates the Cloud skill. Build and submit a new version
separately to update the listing.

The directory reviews every shipped reference, including instructions intended
for other hosts. The profile therefore omits Antigravity sandbox-relaunch
instructions and removes the route to them from each shared authentication
reference. It replaces connection and local-card references with the maintained
files in `references/`. Local findings stay in chat; this package does not
register a local presenter or direct users to an undeclared EU MCP endpoint.
Config's discovery text and the review skill, local-review procedure and review
agent reflect that limit, without card preflight or receipt handoff instructions.
Its one declared hosted connection
and OAuth scopes are unchanged. Portable, Codex and Antigravity source retains
its existing features. Exact text adaptations fail on source drift, and tests
check for undeclared server setup and omitted recovery instructions.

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
