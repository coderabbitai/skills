# CodeRabbit for Orca

The [Orca plugin](../orca-plugin.json) connects agents to CodeRabbit's hosted
MCP server. You can check your account and usage or ask about CodeRabbit's
findings on a pull request you can access. You need Orca 1.4.276 or later
and a CodeRabbit account. No build, API key or CodeRabbit CLI is required.

## Choose your region

The plugin connects to `https://mcp.coderabbit.ai/` in the US. Orca makes
the plugin's server URL read-only. **For an EU organization**, skip the
plugin and add `https://mcp.eu.coderabbit.ai/` directly in Orca's MCP server
settings. Sign in separately for the EU connection.

## Install from the community catalog

1. Open [CodeRabbit in the Orca marketplace](https://orca.dev/plugins/coderabbitai.coderabbit?catalog=community)
   and choose **Open in Orca**.
2. Check that the publisher is `coderabbitai`, review the requested access,
   then install and enable **CodeRabbit**.

If you can't find CodeRabbit in **Settings → Plugins**, refresh the catalog
and search for `CodeRabbit`. If the community catalog is missing, add
`https://github.com/stablyai/orca-community-plugins.git` with the ref `main`
as a marketplace source.

## Install from a local checkout instead

1. Check out a revision of [coderabbitai/skills](https://github.com/coderabbitai/skills)
   that contains `orca-plugin.json` at the repository root.
2. In Orca, open **Settings → Plugins → Add plugin → From a folder**.
   Select the repository root containing `orca-plugin.json`.
3. Review the folder, install **CodeRabbit**, then enable the plugin.
   A local install appears as `local.coderabbit`.

## Sign in

1. In **Settings → MCP servers → From plugins**, open the CodeRabbit entry.
   Check which agents and workspaces can use it, including future workspaces.
   Orca may append a number to the server name if you already have a
   connection named `coderabbit`.
2. Choose **Sign in** and complete the browser flow for your CodeRabbit
   organization. Return to Orca and check for **Signed in**.

## Check the connection

Start a new session with an agent and workspace you enabled. Try this prompt.

> Use CodeRabbit's `connection_status` tool to confirm the connected organization.

Then replace `<PR URL>` with a pull request you can access.

> Summarize CodeRabbit's code review findings on `<PR URL>` by severity. Which findings still need a fix?

Available tools and results depend on your account, organization and granted
permissions.

Orca manages sign-in and shares the connection with the agents you enable.
The plugin declares one remote server. It runs no local commands, installs no
skills or sidebar, and starts no automatic reviews. Reviewing uncommitted
changes requires a separate [CodeRabbit CLI](https://docs.coderabbit.ai/cli)
setup.

See [Orca's guide to plugin MCP servers](https://github.com/stablyai/orca/blob/main/docs/reference/plugin-authoring.md#mcp-servers)
and the [CodeRabbit Privacy Notice](https://www.coderabbit.ai/privacy-policy).
