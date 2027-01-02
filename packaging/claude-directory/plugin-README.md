# CodeRabbit for Claude

CodeRabbit reviews code changes, helps fix review findings, configures your
CodeRabbit connection and repository, investigates Deep Scan security findings
and delegates requested work to CodeRabbit Cloud.

**External AI-generated results:** CodeRabbit, Inc. operates the CodeRabbit
service. When you request a new review, security analysis or service-generated
fix, CodeRabbit sends the selected code and task context to external AI models,
including models operated by **OpenAI and Anthropic**. Those models generate
the review findings, explanations and proposed fixes returned by CodeRabbit.
Claude presents these service-generated results and can independently assess
them or apply fixes within your request. Model selection can vary by operation;
CodeRabbit's [service terms, section 3.3](https://www.coderabbit.ai/legal/terms-of-service)
and [subprocessor list](https://trust.coderabbit.ai/subprocessors) describe its
AI providers and data processing.

The five skills each have a matching agent.

| Skill | Use it for |
| --- | --- |
| `coderabbit-review` | A new local review, existing PR feedback, or a requested review-and-fix cycle. |
| `coderabbit-autofix` | Validating and applying fixes from existing review findings. |
| `coderabbit-config` | Connection readiness, local review setup, and repository configuration. |
| `coderabbit-secure` | Security triage, findings, scans, schedules and follow-up. |
| `coderabbit-cloud` | Delegate a task on a remote branch, check progress and inspect plans or patches. |

Choose the skill from Claude's `/` picker or describe the task. Claude Code
also supports plugin-qualified names such as `/coderabbit:coderabbit-review`.
The matching agents delegate these workflows in a separate context. The review
agent reports findings and proposed fixes; it does not change or publish code.
The Cloud agent is read-only. It can prepare a brief or inspect task results.
All five agents preserve the caller's target and existing user authorization.

To try Cloud without starting work, ask “List recent CodeRabbit Cloud tasks
I can access.” Starting a task sends the approved brief to CodeRabbit and
can use Agent credits for a plan or proposed patch. Starting a task gives
no permission to publish the changes.

## Connect and review

Start with `coderabbit-config`. Sign in through Claude's native CodeRabbit
connection and select your organization. This package connects to the US
service at https://mcp.coderabbit.ai/. This directory package does not provide
an EU MCP connection. If your organization requires EU hosting, do not connect
it to this US service.

For local review, install the official CodeRabbit CLI using its
[installation instructions](https://docs.coderabbit.ai/cli) and complete the
CLI's separate browser sign-in. Reuse an existing installation and login.
Ask “Review my uncommitted changes. Review only; do not edit.” Local review
requires a Git checkout and the host's normal execution and network permissions.
A hosted MCP connection cannot read files on your laptop. Chat-only sessions
can work with remote account, PR and Security data, but cannot run local reviews.

Local CLI review findings appear in chat. This directory package does not
register or launch a local MCP presenter. The declared hosted MCP connection
serves remote workflows independently of local review presentation.

## What the plugin can change

Reading findings, drafting a ticket and estimating a scan do not authorize a
write. The skills require the requested action and target before making changes,
and preserve host permission checks. They do not change Claude's permission
mode, approve their own execution, or run a second agent with permissions skipped.

- **Local code and configuration:** requested fixes edit your checkout and run
  relevant checks. Configuration saves change the local CodeRabbit YAML file.
  Committing, pushing, opening a PR, posting comments or resolving review threads
  requires authorization for that separate action. GitHub CLI may read PR
  threads or make an explicitly requested GitHub change using its own login.
- **Security changes and paid work:** the hosted server can change finding
  severity or disposition, request a fix that may publish a branch and PR, and
  start, retry or resume scans. Scans can consume credits or incur charges.
  Paid starts and recurring paid scans require explicit spending authorization;
  a quote is an estimate, not a purchase or a guaranteed cap.
- **Schedules, automation and deletion:** hosted tools can create, edit and
  delete scan schedules and saved Security learnings. The shared automation
  permission also allows supported automation changes, including running,
  pausing, resuming or deleting an automation. Knowledge permissions allow
  creating, editing or deleting learnings and managing connected knowledge
  repositories. These are persistent remote changes, not local drafts.
- **Tickets, exports and delivery:** Security ticket previews do not create a
  ticket. Filing a draft sends its content to the selected Jira or Linear
  project through an authorized tracker connection. Requested exports contain
  repository findings and must only be saved or sent to the selected destination.

The remote server has a broader catalog than these five workflows. If separately
authorized scopes and account permissions expose them, tools can deliver code
patches and publish PRs, post or delete task comments, create or delete reports,
change repository settings, create or delete connections, and change roles or
seat assignments. Those actions can send data, publish changes, delete saved
objects, incur usage charges, or change access. Installing this plugin or asking
for a review does not authorize them. See the
[current tool catalog](https://docs.coderabbit.ai/api/mcp/tools) and the connected
tool's schema for the actual operation and required permissions.

## Permissions and data

The connection requests hosted read and write access, including coding
tasks, as well as local review and verification setup. Availability still depends on the connected tool, your plan,
repository access and granted OAuth scopes. Use Claude's normal consent flow
to reconnect if a required scope is missing and you want to grant it.

Local reviews send the selected code changes and required repository context to
CodeRabbit through the CLI. Remote MCP calls send the requested identifiers,
parameters and authorized content to CodeRabbit. PR operations exchange data
with GitHub. Ticket filing exchanges the selected draft with the authorized
tracker. Keep secrets and raw customer logs out of replies, exports and tickets.
Connecting alone does not upload local source, start a review or scan, or create
a ticket.

Claude manages connector OAuth; the CLI and GitHub CLI manage their own sign-ins.
The plugin does not read Claude's credential store or copy tokens between these
clients. No credentials are bundled. There are no automatic hooks, bundled
executables, runtime downloads or command components. Local tools operate under
the host's normal permissions.

CodeRabbit handles service data under its
[Privacy Policy](https://www.coderabbit.ai/privacy-policy) and
[Terms of Service](https://www.coderabbit.ai/terms-of-service).
For setup and product details, see the [documentation](https://docs.coderabbit.ai/api/mcp).
For help, contact [CodeRabbit support](https://www.coderabbit.ai/contact-us/support)
or support@coderabbit.ai. Include versions and error IDs, never credentials.

## Source and license

This Claude distribution is generated from the canonical skills and agents in
[coderabbitai/skills](https://github.com/coderabbitai/skills). The source repository
also contains maintainer tests, build tools and other hosts' packages; those are
not installed by this Claude release. The Claude profile adapts connection and
authentication guidance to its declared server and normal host permissions.
Other hosts' recovery commands and local presenter setup are not included.
Review, fixes, repository configuration and security procedures remain shared.
The package is licensed under [MIT](LICENSE).
