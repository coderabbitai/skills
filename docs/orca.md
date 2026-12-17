# CodeRabbit for Orca

The [Orca plugin](../orca-plugin.json) connects your agent to CodeRabbit's
hosted MCP server for code review, security scans and Verify tests.
You need Orca 1.4.276 or later and a CodeRabbit account. No build, API key
or CodeRabbit CLI is required for hosted tools.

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

## What to ask your agent

Give your agent a pull request URL or repository name. These prompts use
existing results and don't start new runs.

| Workflow | Example prompt |
| --- | --- |
| Code review | Which review threads are still open on this pull request? Group them by severity and link to each one. |
| [CodeRabbit Secure](https://docs.coderabbit.ai/security) | Which open Deep Scan findings in this repository should I fix first, and why? |
| [CodeRabbit Verify](https://docs.coderabbit.ai/verify) | Which scenarios failed in the latest Verify run for this pull request? Summarize what went wrong. |
| Autofix | Is Autofix active on this pull request or paused? |
| Triage | Which changes in my Triage queue have the highest priority? |
| Coding Agent | Which of my coding tasks are waiting for an answer? |
| Account and usage | Which organization am I connected to, and how many credits are left? |

The [MCP tool catalog](https://docs.coderabbit.ai/api/mcp/tools) lists the
permissions each workflow needs. With the required access, you can also
request a PR review, start a security scan or run Verify on a pull request.
These actions can consume credits. Installing the plugin starts no runs.

## Review and test local changes

The plugin runs no local commands. Install and sign in to the
[CodeRabbit CLI](https://docs.coderabbit.ai/cli) separately, then run either
command from your checkout.

- `coderabbit review --uncommitted` reviews staged and unstaged changes to tracked files.
- `coderabbit verify --uncommitted` tests those changes in a hosted sandbox.
  This requires CLI 0.9.7 or later and a [configured Verify environment](https://docs.coderabbit.ai/verify/setup).

See [Orca's guide to plugin MCP servers](https://github.com/stablyai/orca/blob/main/docs/reference/plugin-authoring.md#mcp-servers)
and the [CodeRabbit Privacy Notice](https://www.coderabbit.ai/privacy-policy).
