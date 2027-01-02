---
name: coderabbit-cloud
description: Delegate independent work to CodeRabbit Cloud through hosted MCP, check a coding task or retrieve its plan or proposed patch. Use for explicit CodeRabbit Cloud requests and questions about offloading work. Keep ordinary local edits, reviews and CI fixes local.
metadata:
  version: "0.1.0"
---

# CodeRabbit Cloud

Use the host's existing CodeRabbit MCP connection. The cloud agent works on
a remote branch and cannot see the local checkout or this conversation.
Never delegate recursively from a cloud worker.

## Choose the action

- **Setup and connection checks.** When the user asks to set up remote
  tools or check their connected account, use `coderabbit-config` first,
  even when they also want an example of independent work. If the skill
  is absent, point to the MCP setup guide. Setup alone never starts a task.
- **Explain or propose.** For “could this run in the background?” describe
  one independent outcome, what stays local and what would be sent. Answer
  capability questions without launching work. A plan generated in Cloud
  can use Agent credits too.
- **Start a task.** Follow [Handoff](references/handoff.md) for a requested
  private plan or proposed patch. A connection, a generic request to fix
  something or an offer to delegate is not consent to start a task.
- **List tasks.** Use `list_code_tasks` with the requested repository filter
  and pagination. Include archived tasks only on request. Report task IDs,
  titles and current states without starting, resuming or changing work.
- **Check or collect.** Follow [Results](references/results.md) for the
  original task. A status, results or recovery request is read-only.
  Never create a replacement task to get a result.

## Suggestion preferences

Respect “only when I ask” and local-only instructions. If the user asks
how to get proactive suggestions, offer this optional project instruction:

> When substantial work can run independently on a pushed branch, suggest
> one task for CodeRabbit Cloud and say what will stay local. Skip small,
> local-only or overlapping tasks. Ask before starting work that could
> use Agent credits. Do not repeat an offer I decline.

Use the preference in this conversation. Saving it requires a separate
request identifying the destination. For Codex, use the applicable
`AGENTS.md`. For Claude Code, use the applicable `CLAUDE.md`. Check for
imports and existing rules first. Show the exact change and explain who
shares the file. Preserve unrelated instructions and never install hooks
or infer spending permission. If the host cannot save it, show the snippet.

## Working agreement

Keep related implementation and tests together. When the user requests
parallel work, define distinct ownership and confirm the authorized number
of tasks. Keep machine-specific checks, unpushed work and final integration
local. Continue independent local work without repeating the remote assignment.

Check which tools and input schemas the connection advertises. Tool names
below omit host prefixes. Respect organization, region, billing limits and
restricted permissions. If a required operation is missing, explain what
is blocked and offer a local alternative. Do not change access or switch
identities. See the [MCP setup guide](https://docs.coderabbit.ai/api/mcp).

Return the target, task ID, actual state, result and outstanding checks as
available. Leave delivery, plan approval, follow-up turns, archival and
repository writes to separate user decisions. This workflow does not
enable a watcher or change project instructions.
