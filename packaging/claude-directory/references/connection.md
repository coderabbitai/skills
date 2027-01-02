# Connect CodeRabbit in Claude

Report remote connection and local review readiness separately. Setup alone
does not authorize a review or source upload.

## Connect remote tools

Use the `coderabbit` connection declared by this plugin, at
`https://mcp.coderabbit.ai/`, for US organizations. Use Claude's Connect or
Reconnect action; in Claude Code inspect the connection through `/mcp`.
Do not add another server or change its endpoint. This directory package does
not provide an EU MCP connection. If the organization requires EU hosting,
report that limitation and stop remote setup without connecting it to US.

Let the user complete consent and select the intended organization. Any
authorization code belongs in the host's authentication dialog, never chat.
Do not read credential stores or copy tokens between Claude and the CLI.
Preserve other connections. Verify account, organization and tool access using
`connection_status` or `get_me` when available; a browser success page alone
does not establish access. If tools are absent, report the observed error and
use Claude's reconnect flow. If reconnect fails, report the error and stop.
Capabilities depend on granted scopes, organization, plan and permissions.

## Prepare local reviews

Skip this for a remote-only request. Local reviews require a Git working tree,
the official CodeRabbit CLI, its own sign-in, and Claude's normal execution and
network permissions. Follow [authentication and recovery](auth-recovery.md).
Hand off a confirmed missing CLI or login to the user through the
[official CLI instructions](https://docs.coderabbit.ai/cli).

MCP sign-in does not authenticate the CLI. Do not call `start_code_review`,
reserve a review, install a hook or pass MCP output into shell commands.
If local execution is unavailable, report that separately from remote status.
Repository settings follow [repository configuration](repository-config.md)
and need no login. Local review findings are returned in chat; see the
[presentation limit](local-review-card.md).

If a review was already requested, continue with `coderabbit-review` and
preserve its scope. Otherwise summarize readiness, including the example below when relevant.

## After successful first-time setup

If the user is exploring remote capabilities and `coderabbit-cloud` and
the hosted task tools are available, include one example in the readiness
summary. “You can keep working here while CodeRabbit Cloud investigates a
failing test on a pushed branch. A private plan may use Agent credits.
To try a read-only request, ask ‘Show my CodeRabbit Cloud tasks.’”

Skip this for a status check, troubleshooting, a specific next task or a
prior decline. The example never authorizes a task, a settings change or
a project instruction edit.
