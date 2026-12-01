# Claude release inputs

The current Claude 1.4.0 directory release uses the
[Claude directory profile](../claude-directory/README.md). Its dedicated release
branch contains only the installable shared skills, agents and Claude metadata.
The instructions below describe older MCP/runtime candidates, not this profile.

> **Historical.** The package assembler (`scripts/assemble-plugin.py`), the
> bundled-CLI launchers (`scripts/coderabbit`, `scripts/coderabbit-runtime`) and
> the `assemble-mcp-plugin` workflow were removed in Claude plugin 1.3.0: the
> Claude directory scans this whole repository and held the plugin over them.
> They remain in git history at `f0629e0`. Commands below that call them no
> longer run from `main`.

The repository-root Claude 1.3.0 candidate combines remote MCP with standalone
CLI local reviews. It declares no review hook and has no managed-runtime pins.
Its source was `main`; directory validation and publication remained separate.

The 1.3.0 and 1.3.1 files below are historical inputs for the MCP handoff packages.
Independently assembled variants still use the instructions below; they do not
define the repository-root plugin's local-review flow.

`claude-1.3.0.json` pins the assembled Claude MCP plugin to version **1.3.0** and
CodeRabbit CLI **0.9.3**, including archive and executable SHA-256 values for
macOS/Linux ARM64 and x64. It is an input to the existing package assembler,
not a standalone plugin manifest or a statement of directory approval.

Place the verified official executables under `native/<platform>/coderabbit`
beside the manifest. These ignored files are local assembly inputs; the directory
package contains only the readable launcher and hash pins. The assembler checks
each native executable against the manifest before producing a package.

From the repository root:

```sh
python3 scripts/assemble-plugin.py --client claude \
  --artifacts packaging/releases/claude-1.3.0.json \
  --mcp-url https://mcp.coderabbit.ai/ \
  --launcher hook --delivery download \
  --output /absolute/path/to/new-claude-1.3.0-package
```

The matching Claude hook package includes the [MCP changelog](claude-1.3.0.md).
Other clients, versions or launcher modes omit these release notes and their link.
Qualify the exact package before publication. Keep the plugin name `coderabbit`
and the existing directory submission. The historical assembled 1.3.0 candidate
used a separate distribution ref; the later repository-root candidate followed
`main`. The current 1.4.0 directory release instead tracks
`codex/claude-directory-1.4.0`, generated with the Claude directory profile linked
above. Do not submit these historical assembled runtime packages for that release.

For independently assembled variants, use a channel-specific ref such as
`claude-mcp-1.3.0`, not a `v*` tag: `v*` tags trigger the shared standalone release
workflow. A GitHub release for an assembled variant must not replace the shared
skills release as Latest. These historical variant refs are separate from the
current directory release branch.
Disable directory auto-publish before switching its tracked ref, verify the
imported version and data-handling disclosure, then complete the directory's
review/publish flow.

The hosted MCP server requires its own connector submission. The standalone
skills, Codex plugin, and native Claude plugin have independent release channels
and versions. Updating source does not publish any channel.
