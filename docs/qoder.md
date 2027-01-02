# CodeRabbit plugin for Qoder

The native `.qoder-plugin/plugin.json` manifest loads the five canonical skills
and matching agents from this repository, plus the hosted CodeRabbit MCP
connection. There are no Qoder-specific skill copies or automatic review hooks.

This is a source candidate. The commands below require a revision containing
the Qoder manifest; `main` gains it when the source PR merges. The existing
CodeRabbit marketplace listing has its own release process. Adding this
manifest does not publish a listing or update an installed marketplace copy.

## Install from source with Qoder CLI

Install [Qoder CLI](https://docs.qoder.com/cli/installation), then clone this
repository and install its root directory, not its nested `skills/` directory:

```sh
git clone https://github.com/coderabbitai/skills.git coderabbit-skills
cd coderabbit-skills
qoder plugins validate .
qoder plugins install .
qoder plugins list --json
```

For a pinned installation, check out the desired commit or tag before
validation and installation. The default installation scope is user-wide.
Restart Qoder CLI or run `/plugins reload` in its interactive session. The
local plugin is identified as `coderabbit@local`; confirm it is enabled.
Use one CodeRabbit installation in the task to avoid invoking a stale copy.

For a source update, fetch the intended revision in your checkout, validate,
and repeat the local installation command, then reload. Local installation
does not subscribe the checkout to marketplace updates. To remove the local
plugin, use `qoder plugins uninstall coderabbit@local` and reload.

## Sign in and check readiness

Inspect the `coderabbit` connection in Qoder's MCP controls and complete its
browser OAuth flow. Review the permissions and select the intended CodeRabbit
organization. Then ask:

> Use coderabbit-config to check my CodeRabbit connection and local review readiness.

The manifest requests the same permissions as the Claude source package,
including reads, writes, local review and verification setup.
Granted scopes do not replace account permissions or
product access. Inspect the advertised catalog before promising an operation;
additional scopes require separate consent for the requested workflow.

The public `oauth.registrationUrl` is an explicit discovery workaround used
with Qoder Desktop 0.6.2. Keep issuer and TLS validation enabled. A future
Qoder discovery fix must be verified before removing this field.

The default endpoint is US. For an EU organization, change both
`mcpServers.coderabbit.url` to `https://mcp.eu.coderabbit.ai/` and
`mcpServers.coderabbit.oauth.registrationUrl` to
`https://mcp.eu.coderabbit.ai/register` in `.qoder-plugin/plugin.json` before
installation, then authorize that regional connection. US authorization does
not transfer to EU. EU OAuth is not covered by the local US smoke test.

Local reviews additionally require Git and a separately installed,
authenticated [CodeRabbit CLI](https://docs.coderabbit.ai/cli). MCP and CLI
sign-ins are separate. The hosted connector cannot collect your local files.
Once ready, open the repository you want reviewed in Qoder Desktop, or change
to that repository's directory before starting Qoder CLI. The installation
commands above leave your shell in the `coderabbit-skills` checkout. From your
target project's Qoder session, ask:

> Use coderabbit-review to review my uncommitted changes. Review only; do not edit.

Ask `coderabbit-cloud` to list recent coding tasks through hosted MCP.
The Cloud delegate is read-only. Starting a task on a remote branch
requires authorization and can use Agent credits.

Use `coderabbit-autofix` for existing findings and `coderabbit-secure` for Deep
Scan triage. Name the repository for remote reads. A capability question does
not authorize scans, finding changes, tickets or paid work.

## Build a ZIP for Qoder Desktop

From a clean, committed checkout containing the manifest, create an archive
with the plugin manifest directly under the ZIP root:

```sh
git archive --format=zip --output=/tmp/coderabbit-qoder.zip HEAD \
  .qoder-plugin skills agents assets LICENSE docs/qoder.md
unzip -t /tmp/coderabbit-qoder.zip
```

In Qoder Desktop, open **Extensions → Add Plugins → Import plugin** and choose
the ZIP. Verify the version, five skills and one connector, then authorize the
connector if needed. Source and ZIP installs use the same canonical content.
No CLI executable or credentials are bundled. Only committed, explicitly
selected files enter the archive; keep its size within Qoder's 20 MB limit.

For a marketplace update, increment the Qoder manifest version, rebuild from
the final merged revision, and refresh the self-test report for that archive.
Upload through the **existing CodeRabbit listing's version/update flow** using
its authorized publisher account. Do not create a second listing to work around
publisher access. Building or importing this ZIP does not submit it.

## Data and compatibility

Local reviews send selected changes and required context to CodeRabbit. MCP
tools exchange the requested account and repository data with CodeRabbit.
Setup alone does not start a review or upload a diff. Qoder manages MCP OAuth;
the CodeRabbit CLI manages its separate login. Uninstalling a plugin may leave
its OAuth grant active; revoke unwanted access in CodeRabbit as well.

Qoder CLI 1.1.107 on macOS passed manifest validation without warnings, local
installation and reinstallation, enabled-resource discovery, and removal in
an isolated profile. The installed manifest, skills and agents matched source.
No fresh CLI OAuth grant or authenticated CLI MCP operation was exercised.

Desktop 0.6.2 previously loaded all four skills and agents, completed US OAuth,
and passed validate-only Config, one local Review and existing-finding Autofix
checks. This source includes Secure's advertised-schema correction from
[PR #140](https://github.com/coderabbitai/skills/pull/140).
Skill and agent discovery does not prove every workflow or delegated agent
executes successfully. Other operating systems, EU OAuth, paid scans, live
Security writes and inline MCP Apps rendering are not qualified by these checks.

## References

- [Qoder local plugin installation](https://docs.qoder.com/cli/plugins)
- [Qoder manifest reference](https://docs.qoder.com/cli/plugins-reference)
- [Qoder publishing](https://docs.qoder.com/developers/publishing/plugins)
- [CodeRabbit privacy policy](https://www.coderabbit.ai/privacy-policy)
- [CodeRabbit terms of service](https://www.coderabbit.ai/terms-of-service)
- [CodeRabbit support](https://www.coderabbit.ai/contact-us/support)
