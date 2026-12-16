# Hosted MCP client configuration

Merge the snippet for your host into its existing configuration; preserve other
servers. Each host has one `coderabbit` entry at `https://mcp.coderabbit.ai/`.
All snippets target US organizations only. EU organizations must follow the
[official regional setup](https://docs.coderabbit.ai/api/mcp#availability)
instead of using these snippets unchanged; keep the connection name `coderabbit`.
Follow the [client guide](../../docs/hosted-mcp-clients.md) for file locations,
authentication, scope limitations, and availability.

The files contain public endpoint configuration only. They do not include
credentials or establish that a connection has been authenticated. Review
the requested access before connecting. LibreChat requests the same scopes
as the canonical Claude plugin. The [Mastra Code snippet](mastracode.json)
specifies only `connection`, but the client can request broader access.
Follow the [Mastra Code sign-in steps](../../docs/hosted-mcp-clients.md#mastra-code)
to keep the grant limited to the connection check.
