# Connected Codex candidate

The source in this directory belongs to the connected `coderabbit` 1.6.0
listing. Both ZIPs contain five skills including `coderabbit-cloud`.
Ask “List recent CodeRabbit Cloud tasks I can access.” to check the connection
without starting work. An authorized task on a remote branch can use Agent
credits. The skill uses hosted MCP without requiring a local CodeRabbit CLI.
On a host with local execution, start a local code review with the
`coderabbit-review` skill and the separately authenticated CodeRabbit CLI.
The repository root's Codex package has its own version and release
process.

Both profiles request `connection read write review verify:setup` for the US
hosted MCP server, using the [documented scope groups](https://docs.coderabbit.ai/api/mcp#choose-scopes).
Local review and verification setup are separate from the read and write
groups. Both packages request all three areas together.
Review the requested permissions before approving a new connection.
Existing grants may still reflect the older limited request.
Available tools depend on the grant, organization role, repository access and
plan; consent to connect does not approve individual writes or credit use.

Secure operations require a connection with the repository and Security
permissions for the requested action. See the [Secure connection guide](../../docs/mcp.md#coderabbit-secure).

Both profiles wire the native setup action to `coderabbit-config`. The
portable profile keeps its review metadata and declares the OAuth endpoints
required for dynamic client registration by [OpenAI's packaging reference](https://developers.openai.com/plugins/build/plugins).
These endpoints come from the server's [public OAuth metadata](https://mcp.coderabbit.ai/.well-known/oauth-authorization-server).
The base Agent Plugins MCP schema currently rejects per-server extensions.
Use the OpenAI portal to verify its importer before publication.

From a clean checkout with Python 3 and Git, build into new files:

```sh
python3 packaging/codex-connected/build.py portal /tmp/coderabbit-portal.zip
python3 packaging/codex-connected/build.py native /tmp/coderabbit-native.zip
```

Use the portable artifact for partner-portal validation, and extract the native
artifact at a local Codex marketplace's plugin source for a native reader test.
Neither ZIP starts a local process on install. On a local host, ask “Set up
inline CodeRabbit review cards.” The configuration skill can register an eligible
installed CLI using the current user's verified executable path. Hosted-only
clients can still connect to the production server. Portal acceptance, native
installation and a successful card render are separate release checks.
