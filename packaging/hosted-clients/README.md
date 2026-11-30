# Hosted MCP client configuration

Merge the snippet for your host into its existing configuration; preserve other
servers. Each host has one `coderabbit` entry at `https://mcp.coderabbit.ai/`.
All snippets target US organizations only. EU organizations must follow the
[official regional setup](https://docs.coderabbit.ai/api/mcp#availability)
instead of using these snippets unchanged; keep the connection name `coderabbit`.
Follow the [client guide](../../docs/hosted-mcp-clients.md) for file locations,
authentication, scope limitations, and availability.

The files contain public endpoint configuration only. They do not include
credentials or establish that a connection has been authenticated. The
LibreChat snippet requests the same scopes as the canonical Claude plugin;
review those read/write permissions before connecting. Other formats retain
their host's documented URL-based configuration and require checking the
requested OAuth scopes in that host.
