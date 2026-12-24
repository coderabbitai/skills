# MCP-authorized CLI plugin packages

For Claude directory submissions, use the
[Claude directory profile](claude-directory/README.md). It produces a complete
skills-and-agents release from canonical source, with a disclosure-focused README
and no maintainer tools or historical runtime packages. Its release branch keeps
the existing directory listing and repository-root path. The managed-runtime
assemblers discussed below remain historical.

> **Historical.** The package assembler (`scripts/assemble-plugin.py`), the
> bundled-CLI launchers (`scripts/coderabbit`, `scripts/coderabbit-runtime`) and
> the `assemble-mcp-plugin` workflow were removed in Claude plugin 1.3.0: the
> Claude directory scans this whole repository and held the plugin over them.
> They remain in git history at `f0629e0`. Commands below that call them no
> longer run from `main`.

The [root Claude package](../.claude-plugin/plugin.json) uses the four canonical
skills documented in [the main README](../README.md). Configuration and
onboarding use `/coderabbit:coderabbit-config`. The historical setup skill and
pinned-runtime review route below belong to the retired MCP pilot.
Keep the archived skill manifests named `SKILL.md.template` and their
[review agent](mcp/agents/code-reviewer.md.template) named `code-reviewer.md.template`.
These suffixes keep the retired MCP workflow out of skill and agent discovery.
The [active review agent](../agents/coderabbit-review.md) follows the
[canonical review skill](../skills/coderabbit-review/SKILL.md).

## Historical native Claude MCP candidate

This section records the former Claude MCP 1.3.1 candidate. The paths, versions
and workflows in this section describe that historical package, not current
`main` or the standardized root plugin. Its repository root was a complete package.
`.claude-plugin/plugin.json` declares its hosted connection and plugin-qualified
post-tool hook. `cli.json` and `runtime/` pin the existing readable
`scripts/coderabbit-runtime` launcher to CLI 0.9.3. Explicit setup prepares the
runtime; hooks never download it. No generated distribution branch is needed.

The shared review skill and review agent select MCP only when Claude loads them
as native `coderabbit` plugin components and substitutes their plugin root.
Portable skill installs and other hosts retain the standalone CLI instructions.
Explicit CLI-only review is chosen before MCP reservation; failed MCP setup never
switches automatically. The candidate had a separate setup entry point that
read its MCP setup guide. No second broad review skill is registered.

MCP and hooks are inline in the Claude manifest rather than root `.mcp.json` or
`hooks/hooks.json`, which other host loaders can auto-discover. Native Codex,
Cursor, Gemini and Antigravity manifests retain their standalone versions.
Shared `v*` tags follow the standalone versions; the Claude MCP version is
independent. Source archives contain both surfaces, but a portable skill install
does not become the native Claude plugin merely because `cli.json` is present.

For a new Claude release, update its manifest version, matching checked-in
`packaging/releases/claude-<version>.json` and notes, and `runtime/` pins together.
Focused package tests check their consistency. Keep signed artifact provenance,
native hook trust, directory validation, policy approval and publication as
separate checks. The local validator does not replace the portal's policy and
security scan. Do not claim all-platform review qualification from offline checks.

## Independently assembled variants

The historical assembler supported explicit direct, bundled and Codex pilots;
the following instructions require that historical source, not current `main`.
It normalizes the source-only Claude declarations into each package's own
component layout, preserves the standalone CLI guide, and never silently changes
launchers after a failed hook. Codex hook packages remain unavailable until
plugin server identity can be verified.

Setup can also offer repository-specific review settings and path instructions
through the pinned CLI's configuration protocol v2. Configuration is optional,
uses local inspection without sign-in, and previews a validated proposal before
an approved save. A schema or validation failure leaves the file unchanged.

The release operator assembles a complete package before installation. Users do
not run this build step, install Node/Python, or perform a second CLI login.
The `bundled` variant includes native bytes for manual installation. The
`download` variant prepares a pinned native dependency during explicit setup.
The installed plugin uses that verified executable and the host's
normal execution/network permissions. Git must be available for local reviews.

Claude packages request `connection account:read usage:read pull_requests:read review`
OAuth scopes explicitly. Codex discovers OAuth and scopes from the server's
metadata; the verified endpoint must advertise those scopes, including `review`.
The shipped Codex loader rejects server-level `extensions` in portable `mcp.json`,
so do not add authentication fields there. Confirm the granted scopes in the
native browser sign-in flow before qualification. After the host approves `start_code_review`, its trusted
`PostToolUse` hook runs the pinned CLI's normal review using the returned
one-review handoff. The installed `cli.json` fixes this launcher; setup verifies
native hook trust rather than asking the user to choose a launch method. A
separately assembled `direct` package invokes the same CLI through permitted
execution with separate stdin delivery. It is not a runtime fallback when a
hook is unavailable. Neither path reads the host OAuth store. The
handoff may appear in the transcript, so it is scoped to one review and expires.
The synchronous hook's 40-minute cancellation budget covers the bounded launch,
execution and terminal-persistence windows; the old five-minute collector timeout
would terminate a longer review. Qualify the installed host's actual timeout and
output handling. See [Claude hooks](https://code.claude.com/docs/en/hooks) and
[Codex hooks](https://learn.chatgpt.com/docs/hooks).
The CLI delivers findings normally; MCP retrieves the same saved result when
output is unavailable, incomplete or needed in a later session.

## Assemble

Prepare a local JSON file with `version` and an `artifacts` array. Each entry
contains `platform` (`darwin-arm64`, `darwin-x64`, `linux-arm64`, or `linux-x64`),
`path` to the native CLI build, and its approved lowercase `sha256`. Include
all supported platforms in the distribution artifact. A single-platform package
is useful for a bounded local acceptance test, not a universal release.

For `--delivery download`, also include `archive_sha256` for each platform's
official ZIP. The assembler validates the local native artifact as before but
emits only the launcher and checksum metadata; it derives the versioned URL
under `https://cli.coderabbit.ai/releases/` (`nightly/` for nightly pins). Obtain
both hashes from approved CLI release artifacts. No mutable `latest` URL is
shipped. Public release signing/provenance is still a release-operator gate.
Set top-level `plugin_version` explicitly for this delivery mode, independently
of the CLI `version`, and increment it for each published plugin update. Hosts
cache by plugin version; changed source with the same version is not an upgrade.
The assembler changes only its output; native source and standalone versions remain unchanged.

Run:

```sh
python3 scripts/assemble-plugin.py --client claude \
  --delivery download \
  --artifacts /absolute/path/to/approved-artifacts.json \
  --mcp-url "$VERIFIED_CODERABBIT_MCP_URL" \
  --output /absolute/path/to/new-plugin-package
```

Codex hook assembly is unavailable: the current bare MCP tool name cannot prove
that a review start belongs to this plugin. The assembler rejects this combination
before writing a package. Existing standalone Codex distribution is unchanged.
For a separately qualified direct Codex candidate, use `--client codex --launcher direct`;
it includes `mcp.json`, the native manifest, and a portable root manifest with
OpenAI presentation and onboarding metadata. It is not a public-directory approval.

The default `--launcher hook` is for Claude's plugin-qualified MCP tool only.
A manual connection at the same endpoint must not substitute for that identity.
Use `--launcher direct` only for an independently qualified hook-free package;
it records that mode in `cli.json` and never serves as an automatic fallback.
Neither package may bypass a
host's execution or upload permissions. Both require a native CLI whose compiled
Reviewer origin matches the intended environment; the MCP URL does not override
that trust anchor. Dev2 URLs belong only in dedicated preview artifacts.
The endpoint must be the verified HTTPS MCP resource URL for the intended environment.
Both root URLs and URLs with a path are preserved exactly;
there is no default production endpoint. Do not put credentials in the URL.

The assembler verifies hashes and native executable headers, copies only plugin
components, and writes a credential-free artifact inventory. It does not download,
execute, sign, notarize, publish, or claim provenance for the input binaries.
Supply signed/notarized artifacts through the CLI release process where required.
The runtime launcher checks the shipped digest before execution; this detects
corruption, not malicious replacement of both binary and manifest.

Use **Actions → Assemble bundled MCP plugin pilot → Run workflow** to build
a single-platform test artifact. Select the client, launcher and delivery mode.
Supply the exact CLI version, platform, native executable HTTPS URL, approved
SHA-256, official ZIP SHA-256 for download delivery, and verified MCP URL. The workflow
validates inputs, verifies the downloaded artifact, and uploads a tar archive
plus checksum for three days. It does not execute the downloaded binary or
publish a release. Extract the tar archive before client installation; it
preserves executable permissions. Run once per platform for separate pilots.

Tagged releases continue to distribute the shared standalone CLI skills, alongside
the independently versioned native Claude plugin. Portable installers use their
standalone route; a tagged source archive is not a separately assembled Codex or
bundled package. The direct Codex pilot uses local marketplace installation. Claude hooks require native trust and the plugin-qualified
connection; qualify each intended distribution channel separately.
Publish an assembled variant only after its archive/import behavior is verified.
The native Claude root package requires no assembly, but its actual installation
channel must still be qualified separately.

## Install a Codex pilot locally

Assemble with `--client codex --launcher direct` first, or extract a complete Codex package. Put
that assembled folder in a local marketplace using the
[official OpenAI marketplace format](https://developers.openai.com/plugins/build/plugins).
Use a new marketplace folder so the copy does not nest inside an old package.

If `coderabbit-local-pilot` is already registered from a different folder, remove
only that pilot registration with
`codex plugin marketplace remove coderabbit-local-pilot` before adding the new
folder. Alternatively, update the package in its existing marketplace folder.
Keep the published marketplace and unrelated registrations.

```sh
package="/absolute/path/to/new-plugin-package"
marketplace="/absolute/path/to/new-local-marketplace"
mkdir -p "$marketplace/.agents/plugins" "$marketplace/plugins"
cp -R "$package" "$marketplace/plugins/coderabbit"
cat > "$marketplace/.agents/plugins/marketplace.json" <<'JSON'
{
  "name": "coderabbit-local-pilot",
  "interface": {"displayName": "CodeRabbit local pilot"},
  "plugins": [{
    "name": "coderabbit",
    "source": {"source": "local", "path": "./plugins/coderabbit"},
    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
    "category": "Developer Tools"
  }]
}
JSON
codex plugin marketplace add "$marketplace"
```

Restart the desktop app. In its Plugins Directory, select **CodeRabbit local
pilot** and install `coderabbit`. A CLI with `plugin add` can instead run
`codex plugin add coderabbit@coderabbit-local-pilot`. Start a fresh session in
the intended Git repository and run CodeRabbit setup to verify permitted execution
and separate stdin delivery. This direct candidate contains no review hook. Keep one
CodeRabbit plugin enabled while testing; preserve the published listing and
matching MCP connections. This registers a manual pilot, not a public release.

## Public directory submission

The native bundle is a manual-channel pilot. It is not a Claude directory
submission artifact: the [current directory checklist](https://claude.com/docs/plugins/pre-submission-checklist)
requires every plugin file to be under 5 MiB, while native CLI executables exceed
that limit. The local Claude validator checks only a subset of directory rules;
even `--strict --profile directory` passing does not establish portal acceptance.
The `download` variant addresses this packaging limit by shipping readable
scripts and pin metadata, with no compiled files or `bin/` directory. Explicit
setup downloads to a versioned user cache outside the plugin, verifies both
hashes, and checks the version. Hooks never download. Read
[runtime preparation](mcp/skills/setup/references/runtime-install.md) for storage
and permission behavior. This does not establish portal acceptance, all-platform
runtime qualification, or approval to publish an unqualified CLI build. Do not
present connector registration alone as a working local review.

Keep the existing `coderabbit` plugin name and update the existing listing.
[Delisting](https://claude.com/docs/plugins/submit#withdraw-or-delist-a-plugin)
stops updates and may remove existing users' copies. The official Claude Code
marketplace and Claude's directory are separate channels: an official-marketplace
entry pinned to a Git SHA needs its catalog reference updated; a directory
submission follows its configured branch or tag after review and publication.
Merging to a directory's tracked branch can trigger a scan and automatic
publication when enabled. Check the tracked source and publish settings before
merging; an unchanged official-marketplace pin does not protect the directory.
The directory's repository and plugin folder cannot change after submission.
The existing listing keeps this repository and root path and can track `main`
once this native package is merged. Retire the temporary distribution-branch
tracking in the portal at that point; preserve the standalone skill routes and
obtain publication approval separately. Changing that
reference starts a new scan; the last published version stays live meanwhile.
After the new version passes, select **Publish** or **Publish update** in the
portal and follow its review/publish setting. Changing the reference and
passing its scan do not complete that publication step. Later updates follow
the configured publication setting.

Submit the hosted server separately as an [MCP connector](https://claude.com/docs/connectors/building/submission),
even when a plugin references it. Preserve the same endpoint when pairing the two
from the same publisher organization. Account and PR tools can run remotely;
local code collection still requires a compatible CLI in an execution-capable
host. Chat-only surfaces must not promise local file access.

Claude's [manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference#standard-layout)
also says packages with a `bin/` directory are not installed in Claude Chat or
Cowork. Qualify local execution separately from remote account/PR access.
Download packages keep the runtime outside the versioned plugin root, using the
same user cache for both hosts and for setup/hook execution. Their launcher can
also accept an explicit persistent `--data-dir`, but setup and the registered
hook must use the same location. Host plugin-data variables are not exported to
Claude's Bash tool, so an implicit switch between cache and hook environment
would prepare one directory and launch from another; this package avoids that.

For Codex, use its [current packaging requirements](https://developers.openai.com/plugins/build/plugins)
and qualify the actual target loader. Hook assembly is blocked on verified plugin
server identity, independently of OpenAI's public-directory restriction on hooks.
The separately assembled `direct` package still requires safe stdin delivery and
local-execution qualification. Do not offer it as a fallback for an unavailable hook.

## Validate

```sh
python3 -m json.tool .claude-plugin/plugin.json > /dev/null
python3 -m py_compile scripts/assemble-plugin.py
```

These checks validate manifest JSON and assembler syntax only. The former
packaging test suite has been removed; these checks do not replace its assembly,
launcher or native-loader coverage and do not establish authentication.
Before publication, unpack the real artifact under a path with spaces and verify:

- A clean machine with no global CodeRabbit CLI can run bundled `--version`.
- The installed artifact digest matches the approved CLI build.
- Both clients discover the packaged MCP connection and setup skill.
- Hook packages load the post-hook through the host's installation and trust flow;
  direct packages contain no hook and run only through permitted execution.
- One host browser sign-in connects CodeRabbit; no CLI login is requested.
- A fixture review uses the selected launcher once after an approved start and
  preserves requested base, scope and files; a denied start performs no upload.
- Complete CLI output and MCP retrieval have identical canonical findings and
  totals. Hidden hook output, a killed CLI and truncated output retrieve the
  original review instead of starting a second one.
- Failed/revoked authentication, missing permissions, upload uncertainty, and
  paid continuation do not silently start another review or change scope.
- The shipped platform matrix, code signature, executable permissions, package
  size limits, and client installation behavior pass on each supported target.
