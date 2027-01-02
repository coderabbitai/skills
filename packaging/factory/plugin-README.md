# CodeRabbit for Factory Droid

This plugin provides `coderabbit-review`, `coderabbit-autofix`,
`coderabbit-config`, `coderabbit-secure` and `coderabbit-cloud`, with matching Droid delegates and
the hosted CodeRabbit MCP connection. It does not run reviews automatically.

Connect the CodeRabbit server through Droid's MCP controls. Local reviews also
require Git and a separately installed, authenticated CodeRabbit CLI. From your
target repository, ask:

> Use coderabbit-config to check my connection and local review readiness.

Ask “List recent CodeRabbit Cloud tasks I can access.” to try Cloud in
read-only mode. The Cloud Droid can prepare a brief or inspect results.
Starting a task on a remote branch requires authorization and can use Agent
credits.

You can also ask for a review, fixes to existing findings, configuration work or Deep
Scan investigation. Reviews exchange selected code and necessary context with
CodeRabbit; MCP operations exchange the requested account and repository data.
Setup does not authorize scans, edits or paid operations.

See the [Factory setup guide](https://github.com/coderabbitai/skills/blob/main/docs/factory.md)
for regional configuration, source updates and validation limits, and
[CodeRabbit CLI documentation](https://docs.coderabbit.ai/cli) for local setup.
