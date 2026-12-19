# Distribution Channels

Last verified: 2026-10-01; Claude directory row reverified 2026-12-02; published Codex package reverified 2026-11-11; tagged archive reverified for `v1.2.2`.

This file is the repository's operating inventory for where CodeRabbit skills and adjacent agent integrations are distributed. Public user-facing install guidance belongs in `README.md`; in-development and maintainer-only channels should stay here until they are ready to launch.

## Current source consolidation (not publication evidence)

The current source exposes `coderabbit-review`, `coderabbit-autofix`,
`coderabbit-config`, and `coderabbit-secure`. Autofix is a dedicated entry point
for existing findings; review includes PR feedback and requested fixes;
configuration includes connection and onboarding. Four thin agents match the
skills; the review delegate remains report-only. Claude, Gemini and Antigravity
load the Markdown delegates; the qualified Codex plugin loader exposes the four
skills without registering packaged agents. Active source packages contain only
skills and agents as workflow components; there are no command wrappers.
Existing published versions and the observations below retain their historical
names until their own updates.
No marketplace publication is implied by this source change.

## Channels

| Channel | Status | Source of truth | Notes |
| --- | --- | --- | --- |
| [Skills over MCP](https://modelcontextprotocol.io/extensions/skills/overview) | In development, source only | [Hosted release manifest](hosted/manifest.json) | Read-only PR feedback for the hosted server. A server release pins the reviewed commit and file digest separately. The four portable skills and plugin installs are unchanged. |
| Claude MCP plugin | 1.4.1 source candidate; not published | Repository root on `main`, `.claude-plugin/plugin.json` | Remote MCP tools plus standalone CLI local reviews, with separate sign-ins. No automatic review hook or managed local runtime. Portal validation and publication remain separate. |
| Assembled MCP variants | Paused; not published | `packaging/mcp/` (assembler and launchers removed in 1.3.0; see git history at `f0629e0`) | Bundled/direct/Codex pilots can no longer be assembled from `main`. Codex hook assembly is blocked on verified server identity; direct packages require separate qualification. |
| Skills package (`npx skills add coderabbitai/skills`) | Live | `README.md`, `skills/` | Canonical multi-agent distribution path for 35+ skills-compatible agents. |
| OpenCode V2 skill catalog and hosted MCP | Local source candidate; not submitted or published | `skills/index.json`, `docs/opencode.md`, `packaging/opencode/` | HTTP catalog references the four canonical skill directories. US/EU MCP examples use native OAuth. No OpenCode runtime, authentication, or MCP Apps qualification performed. |
| Tagged GitHub release archive (`coderabbit skills`) | Live; `v1.2.2` | [Latest release](https://github.com/coderabbitai/skills/releases/tag/v1.2.2), `.github/workflows/release.yml`, [skills install docs](https://docs.coderabbit.ai/cli/skills) | Released from standalone maintenance commit `0b18e5b7c498f614cd5a496215525535a4338d96`. Archive/checksum verification and the CLI catalog passed for review, autofix, and configuration. `v1.2.1` was withdrawn from Latest after the CLI rejected missing configuration-skill version metadata. |
| Claude Code plugin marketplace | Live | `.claude-plugin/plugin.json`, `skills/`, `agents/` | Official marketplace source: `coderabbitai/skills`. Migration from the legacy `coderabbitai/claude-plugin` repository completed on 2026-05-01. |
| Claude directory (claude.ai, desktop, Cowork) | Live 1.3.4; corrected 1.4.0 submitted | Existing `coderabbit` listing tracks `codex/claude-directory-1.4.0`; [Claude directory profile](packaging/claude-directory/README.md) | Submitted 2026-12-02: `bf356c9` aligns the review skill, procedure and agent with chat-only presentation. Built from clean source `ff3cf32`; 29 files, 146108 bytes, SHA-256 `b58d3aa9a61a3e100e0542070c1c8b893ca10b514e9c10f9c1096473d191a647`. The preceding `a725bb4` passed validation, security and directory policy; its publication was requested. Both remove other-host permission recovery and undeclared MCP setup and disclose external AI generation and providers. The package retains all four skills and agents at version 1.4.0. Check the latest commit's scan before publication; Anthropic must also clear the existing reviewer hold. `5411684` still serves as 1.3.4. |
| Orca hosted MCP plugin | [1.3.0 in the community catalog](https://orca.dev/plugins/coderabbitai.coderabbit?catalog=community), 1.3.1 source candidate | [Root manifest](orca-plugin.json), [setup guide](docs/orca.md) | Orca 1.4.276+ uses native sign-in for the US server. The [directory indexes version tags](https://orca.dev/plugins/add/). After the next standalone release, refresh the catalog and check that `code review`, `secure`, `security` and `verify` each find CodeRabbit. |
| Qoder native plugin | 1.4.2 source candidate; existing public listing remains separate | `.qoder-plugin/plugin.json`, shared `skills/` and `agents/`, [setup guide](docs/qoder.md) | Local CLI/source installation and Desktop ZIP import. Keep the `coderabbit` identity; update the existing listing through its authorized publisher, not a new listing. Source support does not establish marketplace publication or client feature parity. |
| Factory Droid native plugin | 1.4.1 source candidate; not submitted to Factory's marketplace | `packaging/factory/`, shared `skills/` and `agents/`, [setup guide](docs/factory.md) | Builds a local marketplace and native plugin with root `mcp.json` and Droid adapters. MCP OAuth and the separate CodeRabbit CLI sign-in are required for their respective workflows. Source packaging does not establish authenticated workflow readiness or bot seat exemptions. |
| Cursor native plugin marketplace | Repo-packaged, publication should be verified | `.cursor-plugin/plugin.json` | Repo contains marketplace manifest; treat public listing as separate verification work. |
| Gemini CLI native extension | Released source in `v1.2.2`; skills-and-agents source candidate | `gemini-extension.json`, `skills/`, `agents/` | Current source uses native skill activation and has no command wrappers. The published tag retains its historical commands and names; install guidance is in the [README](README.md#gemini-cli-extension). Verify gallery listing separately. |
| Antigravity App / CLI plugin | Existing Marketplace listing; 1.4.7 source candidate | Root `plugin.json`, `mcp_config.json`, `.antigravity-plugin/README.md`, shared `skills/` and `agents/` on `main` | The 1.3.0 source passed installed OAuth, account/usage/PR and CLI review checks on 2026-11-18. The 1.3.1 package puts setup in the shared skills directory for Marketplace ZIPs. Google's weekly crawler reads versioned changes on `main`. See [release and QA](docs/antigravity-release.md). |
| Connected Codex listing | 1.4.0 source candidate; publication unverified | [Connected package profiles](packaging/codex-connected/README.md) | The source profiles share four skills and the hosted five-scope connection. Compatible desktops can register the local CLI presenter during configuration. |
| Codex plugin marketplace | Live code review; expanded source pending | Published `1.1.4` package; `.codex-plugin/plugin.json`, `skills/`, `assets/` | The published package verified 2026-11-11 contains only `skills/coderabbit-review/SKILL.md`, which runs local CLI review and reads NDJSON; it contains no autofix skill or PR-prompt heading reader. The root `1.3.0` source manifest references the four shared standalone skills; publishing that expanded package is separate from updating existing heading readers. |
| VS Code / Cursor / Windsurf IDE extension | Live, separate distribution | CodeRabbit IDE extension docs | Complements skills; not a replacement for `SKILL.md` installs. |
| GitHub Marketplace app (PR reviews) | Live, separate product channel | CodeRabbit GitHub Marketplace listing | Product distribution, not a skills install path. |
| Junie CLI custom marketplace | Source catalog candidate; installation unqualified | `packaging/junie/marketplace.json`, canonical root Claude plugin on `main`, [Junie source guide](docs/junie-marketplace.md) | Add the direct JSON catalog URL in Junie. Its GitHub source references the existing plugin without copied skills, new endpoints or changes to `.claude-plugin/`. Built-in JetBrains catalog placement, source-resolution/runtime qualification, granted-scope parity and MCP Apps rendering are not established. |

## Additional hosted clients

The [hosted client guide](docs/hosted-mcp-clients.md) and
[configuration snippets](packaging/hosted-clients/) provide direct setup paths
for Amp, Augment, [Mastra Code](docs/hosted-mcp-clients.md#mastra-code),
[T3 Code](docs/hosted-mcp-clients.md#t3-code), Warp, Copilot CLI, LibreChat
and LM Studio. Snippets default to the US endpoint.
The guide covers EU setup and includes a US installation URI for LM Studio.
These recipes do not establish a public marketplace listing, completed OAuth
or MCP Apps qualification. The guide also describes limitations for Copilot
cloud, Emergent and Zed discovery.

## CodeRabbit Secure availability

The source package includes `skills/coderabbit-secure/`. Claude and Antigravity
declare hosted MCP connections. A portable installation uses the host's
configured CodeRabbit server. The source change does not establish a tagged
release or marketplace publication. See the [connection guide](docs/mcp.md#coderabbit-secure).

## Configuration skill availability

The shared `skills/` directory includes `coderabbit-config` for onboarding and
repository settings. The published [standalone `v1.2.2` archive](https://github.com/coderabbitai/skills/releases/tag/v1.2.2)
contains the earlier configuration-only skill, alongside separate review and autofix skills. Source packages for
Claude, Cursor, Codex, Gemini, Antigravity, and the skills installer reference the
shared skill with the invocation names documented in the README. Marketplace publication remains
channel-specific. The historical MCP assembler is paused; active packages use the separately
installed CLI for repository configuration, which does not require MCP.
Source configuration skill 0.3.0 adds repository-informed temporary YAML proposals
and checks settings-schema support separately from agent protocol 2. The
standalone `v1.2.2` archive still carries configuration skill 0.1.0. Published
packages receive repository analysis and authoring improvements through their
release process. Local source installs, including the Antigravity checkout
installation documented in the README, can use them before publication. Neither
source installation nor package publication establishes hosted inline-rule
availability.

## Maintenance checklist

- When README install text changes, verify this table still matches the recommended paths.
- When the release workflow or asset names change, update the tagged GitHub release archive row and its verification note.
- When a new marketplace manifest is added, record whether it is only packaged in-repo or publicly published.
- When the Gemini manifest or bundled components change, rerun `gemini extensions validate .`.
- When the Antigravity manifest or plugin schema changes, rerun `agy plugin validate .`.
- If a channel moves to another repository, keep the status here and link the new owner repo in the note.
- If a channel is deprecated, keep it in this file until all docs and install references are removed.
