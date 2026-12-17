# CodeRabbit source marketplace for Junie CLI

The [Junie catalog](../packaging/junie/marketplace.json) references the existing
CodeRabbit plugin in `coderabbitai/skills` on `main`. It reuses the canonical
skills, agents, branding and hosted MCP declaration from that plugin.

The catalog lives under `packaging/junie/` and is loaded by its direct JSON
URL. It adds no catalog to `.claude-plugin/` and changes no existing plugin
manifest, component or connection setting.

## Status

This is a source catalog candidate using Junie's documented support for
Claude-format marketplaces loaded from an HTTP(S) JSON URL. The entry uses
the Claude marketplace format's GitHub source object to reference the
canonical plugin on `main`.

Installation, remote source resolution, component loading, OAuth scope
handling and runtime behavior have not been qualified in Junie. This is not
a listing in the built-in `JetBrains/junie-extensions` catalog and does not
establish MCP Apps rendering or compatibility with JetBrains AI Assistant.

## Add the source marketplace

In an interactive Junie CLI session:

1. Open `/extensions`, select **Marketplaces**, and choose **Add marketplace**.
2. Enter the catalog URL:
   `https://raw.githubusercontent.com/coderabbitai/skills/main/packaging/junie/marketplace.json`.
3. Find `coderabbit` in the `coderabbit` marketplace and choose the intended
   project or user installation scope. Review the referenced package before
   installing it.

The same catalog can be added inline:

```text
/extensions marketplace add https://raw.githubusercontent.com/coderabbitai/skills/main/packaging/junie/marketplace.json
```

Use the JSON URL, not the repository shorthand: this repository does not
provide a root marketplace index. The URL becomes available on `main` after
the catalog change is merged. Use **Update** in the installed extension's
menu to pull later source changes; Junie does not automatically replace
cached git or URL marketplace packages.

## Hosted MCP and local reviews

Check your CodeRabbit region before signing in. The plugin declares one
hosted MCP connection named `coderabbit` and requests explicit OAuth scopes.

- **EU** — If you use `https://app.eu.coderabbit.ai/`, skip the plugin's US
  connection. Add `https://mcp.eu.coderabbit.ai/` separately using
  [Junie's MCP settings](https://junie.jetbrains.com/docs/junie-cli-mcp-configuration.html)
  and authorize only the EU connection.
- **US** — Authorize the plugin's `https://mcp.coderabbit.ai/` connection in
  your browser and select your CodeRabbit organization.

See [CodeRabbit's regional guidance](https://docs.coderabbit.ai/api/mcp#availability).
Inspect the permissions actually granted for the selected connection. The
manifest's requested scopes do not prove that Junie imports or grants them
unchanged.

Local uncommitted-code reviews use the separate CodeRabbit CLI and its own
authentication, as described by the canonical `coderabbit-review` and
`coderabbit-config` skills. Adding a marketplace or a remote connection alone
does not start a review or upload local files. Host permissions and available
tools still govern which workflows can run.

## Claude source boundary

The Claude directory listing has its own source and publishing settings.
If its configured source includes this change, a normal source scan may run.
This catalog does not edit Claude's
`.claude-plugin/` metadata, canonical skills, agents, commands or MCP
declaration. The Junie catalog is installation metadata outside those paths;
it does not duplicate or override the plugin's version or components.

The catalog does not change the Claude listing's publishing settings or
submit a version for review. Directory importer behavior has not been tested.

## Maintainer references

- [Junie extension marketplaces](https://junie.jetbrains.com/docs/junie-cli-extensions.html)
- [Junie MCP configuration and OAuth](https://junie.jetbrains.com/docs/junie-cli-mcp-configuration.html)
- [Claude-compatible marketplace format](https://code.claude.com/docs/en/plugins/create-marketplace)
- [GitHub plugin source fields](https://code.claude.com/docs/en/plugins/marketplace-reference#github-plugin-source)
- [Canonical CodeRabbit plugin](../.claude-plugin/plugin.json)
