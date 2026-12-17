# Connected Codex candidate

The source in this directory belongs to the connected `coderabbit` 1.4.0
listing. Both ZIPs contain the same four skills, including `coderabbit-secure`. The portable listing
uses the original OAuth declaration and review metadata. The native Codex
reader uses its own manifest and native `scopes` field for the same hosted
server and five scopes. The repository root's skills-only Codex package has
its own version and release process.

Both profiles wire the native setup action to `coderabbit-config`. The
portable server-level OAuth extension follows [OpenAI's packaging reference](https://developers.openai.com/plugins/build/plugins).
The base Agent Plugins MCP schema currently rejects per-server extensions.
Use the OpenAI portal to verify its importer before publication.

## Sign in for CodeRabbit Secure

The five [base scopes](mcp.json) omit `repositories:read` and `security:read`.
To look up repositories and triage findings, add both to your existing scopes.
Use the server name shown by `codex mcp list` in place of `coderabbit`.
The example keeps all five base scopes. Include any others you already use,
since `--scopes` overrides the scope list for this login.

```sh
codex mcp login coderabbit --scopes connection,account:read,usage:read,pull_requests:read,review,repositories:read,security:read
```

Approve access in the browser and start a new Codex session. If a read fails
with `insufficient_scope`, add all read scopes listed in `required_scopes`
(or `required_scope`) to the login command. Sign in again and retry only the
blocked read.

Add `security:write` only for an explicitly requested, authorized action that
requires it, such as updating a finding's severity or state, or starting a scan.
Check the tools your connection offers and the [Secure connection guide](../../docs/mcp.md#coderabbit-secure).

## Build the packages

From a clean checkout with Python 3 and Git, build into new files:

```sh
python3 packaging/codex-connected/build.py portal /tmp/coderabbit-portal.zip
python3 packaging/codex-connected/build.py native /tmp/coderabbit-native.zip
```

Use the portable artifact for partner-portal validation, and extract the native
artifact at a local Codex marketplace's plugin source for a native reader test.
Neither ZIP starts a local process on install. On a local host, ask “Set up
inline CodeRabbit review cards.” The configuration skill can register an eligible
installed CLI using the current user's verified executable path. Hosted-only
clients can still connect to the production server. Portal acceptance, native
installation and a successful card render are separate release checks.
