# CodeRabbit plugin for Factory Droid

This source candidate bundles the five canonical CodeRabbit skills, five Droid
adapters to the shared agents, and the hosted MCP connection. It has not been
submitted to Factory's official marketplace. Use a revision containing these
files; packaging does not publish or update an existing listing.

## Install from source

Install [Droid CLI](https://docs.factory.com/droid-cli/cli-reference), clone this
repository, and select the intended revision. With Python 3 available, run from
the checkout root, choosing an output directory outside the checkout that does
not already exist:

```sh
python3 packaging/factory/build.py /tmp/coderabbit-skills
droid plugin marketplace add /tmp/coderabbit-skills
droid plugin install coderabbit@coderabbit-skills --scope user
droid plugin list --scope user
```

The local marketplace's registered name follows the directory name. Keep it
`coderabbit-skills` for these commands. The generated `coderabbit/` directory is
the plugin root. Factory's root `mcp.json` conflicts with Antigravity's strict
validation, so the build keeps client-specific files out of the shared root.
Use `/plugins` in Droid to inspect the installed package. After updating the
source, rebuild into a fresh directory, replace your previous generated
marketplace with that build, and refresh it:

```sh
droid plugin marketplace update coderabbit-skills
```

To remove this installation:

```sh
droid plugin uninstall coderabbit@coderabbit-skills --scope user
droid plugin marketplace remove coderabbit-skills
```

Native Factory packages do not translate `agents/` automatically. The `droids/`
adapters explicitly load the canonical delegates using `${DROID_PLUGIN_ROOT}`;
their skills and authorization rules remain shared with other clients. No
automatic review hooks or command wrappers are included.

## Connect and use

Inspect `droid mcp list`, then complete the CodeRabbit connection's OAuth flow
in Droid. Review the requested permissions and select the intended organization.
The scope array in root `mcp.json` matches the Claude source package. Granted
scopes do not bypass account permissions or product access.

The default endpoint is US. For an EU organization, change
`mcpServers.coderabbit.url` in the generated `coderabbit/mcp.json` to
`https://mcp.eu.coderabbit.ai/` before installation and authorize that regional
connection separately. Reapply that endpoint choice after rebuilding.

Local reviews additionally need Git and an installed, authenticated
[CodeRabbit CLI](https://docs.coderabbit.ai/cli). CLI and MCP sign-ins are separate.
From the repository you want reviewed, ask Droid:

> Use coderabbit-config to check my CodeRabbit connection and local review readiness.

Then, for a review without edits:

> Use coderabbit-review to review my uncommitted changes. Review only; do not edit.

Ask `coderabbit-cloud` to list recent coding tasks through hosted MCP.
The Cloud delegate is read-only. Starting a task on a remote branch
requires authorization and can use Agent credits.

Use `coderabbit-autofix` for existing findings and `coderabbit-secure` for Deep
Scan work. Local reviews send selected changes and necessary context to
CodeRabbit; MCP operations exchange requested account and repository data.
Installing this package does not start a review, scan or paid operation.
Uninstallation may leave the OAuth grant active; revoke unwanted access in
CodeRabbit as well.

## Validation

Run the repository checks in [CONTRIBUTING.md](../CONTRIBUTING.md), then install
from a clean checkout using the commands above. Inspect `/plugins` and `/droids`
for the five skills and five delegates, and check `droid mcp list`. Installation
alone does not verify OAuth, local review, fix execution or Security workflows.

On 2026-12-09, Droid CLI 1.30.0 on macOS installed and refreshed the generated
marketplace in an isolated profile. It listed CodeRabbit as enabled and
discovered its HTTP MCP server as requiring authentication. The package checks
passed, including the shared Antigravity validator with no warnings. OAuth,
delegated execution, Windows, EU and authenticated review/fix workflows remain
unverified; no Factory account or voucher was configured by these checks.

## References

- [Factory plugins and marketplaces](https://docs.factory.com/harness/plugins)
- [Factory MCP configuration](https://docs.factory.com/harness/mcp)
- [Factory custom droids](https://docs.factory.com/harness/subagents)
- [CodeRabbit privacy policy](https://www.coderabbit.ai/privacy-policy)
- [CodeRabbit terms](https://www.coderabbit.ai/terms-of-service)
