# CodeRabbit source marketplace for Junie CLI

This repository's `.claude-plugin/marketplace.json` indexes the existing
CodeRabbit plugin at the repository root. It reuses the canonical skills,
agents, branding and hosted MCP declaration; it does not copy them into a
separate Junie package.

## Status

This is a source catalog candidate. Junie documents support for Claude-format
marketplaces, but installation, component loading, OAuth scope handling and
runtime behavior of this package have not been qualified in Junie. It is not
a listing in the built-in `JetBrains/junie-extensions` catalog, and it does not
establish MCP Apps rendering or compatibility with JetBrains AI Assistant.

## Add the source marketplace

In an interactive Junie CLI session:

1. Open `/extensions`, select **Marketplaces**, and choose **Add marketplace**.
2. Enter `https://github.com/coderabbitai/skills`.
3. Find `coderabbit` in the `coderabbit` marketplace and choose the intended
   project or user installation scope. Review the referenced package before
   installing it.

Junie also documents `/extensions marketplace add coderabbitai/skills` for
adding the source inline. Use **Update** in the installed extension's menu to
pull later source changes; Junie does not automatically replace cached git
marketplace packages.

## Hosted MCP and local reviews

Choose the connection for your organization's region before authorizing.
The existing Claude manifest declares the US endpoint
`https://mcp.coderabbit.ai/` and its explicit OAuth scopes. For a US
organization, complete Junie's browser-based authorization for that
connection and select the intended CodeRabbit organization.

For an EU organization, skip the declared US connection. Use Junie's manual
hosted-server setup with `https://mcp.eu.coderabbit.ai/`, authorize that EU
connection, and follow the regional guidance in the
[MCP connection guide](mcp.md). Never copy tokens between hosts or regions.

Inspect the permissions actually granted for the selected connection. The
manifest's requested scopes do not prove that Junie imports or grants them
unchanged.

Local uncommitted-code reviews use the separate CodeRabbit CLI and its own
authentication, as described by the canonical `code-review` and
`coderabbit-setup` skills. Adding a marketplace or a remote connection alone
does not start a review or upload local files. Host permissions and available
tools still govern which workflows can run.

## Maintainer references

- [Junie extension marketplaces](https://junie.jetbrains.com/docs/junie-cli-extensions.html)
- [Junie MCP configuration and OAuth](https://junie.jetbrains.com/docs/junie-cli-mcp-configuration.html)
- [Claude-compatible marketplace format](https://code.claude.com/docs/en/plugins/create-marketplace)
- [Canonical CodeRabbit plugin](../.claude-plugin/plugin.json)

The marketplace entry uses `source: "./"`, relative to this repository's root.
The plugin manifest remains authoritative for its version and connection;
the catalog does not declare a second plugin version or another endpoint.
