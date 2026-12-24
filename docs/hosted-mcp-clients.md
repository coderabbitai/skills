# Connect CodeRabbit in other MCP clients

CodeRabbit is the governance and control layer for agentic software development
helping developers trust AI written code.

Use the hosted connection for CodeRabbit account and repository tools. Install
the [portable skills](../README.md#skills-installer) and the standalone CLI
separately when your agent needs local code review. MCP sign-in and CLI sign-in
are separate.

Self-hosted CodeRabbit cannot connect to this service. For organizations
using hosted CodeRabbit, available tools depend on the Git platform, plan,
account permissions and approved OAuth scopes. GitHub Cloud has the widest
tool support. Check the tool list for your connection.

`list_pull_requests` and `get_pull_request` require a GitHub account linked
to CodeRabbit. Signing in with GitHub does this automatically. Enterprise
SSO users may need to link it in CodeRabbit or ask an administrator. See
[MCP availability](https://docs.coderabbit.ai/api/mcp#availability).

**The snippets and LM Studio installation URI use the US region.** Add one
server named `coderabbit` using `https://mcp.coderabbit.ai/`. If you sign in at
`app.eu.coderabbit.ai`, use `https://mcp.eu.coderabbit.ai/` instead. Keep the
same server name and sign in separately for that region. See
[regional connection guidance](https://docs.coderabbit.ai/api/mcp#availability).

The server uses Streamable HTTP and browser OAuth with PKCE. It does not accept
a CodeRabbit REST API key as an alternative to OAuth. Each connection is for
one organization. Follow the host's browser sign-in and review the consent
screen before connecting.

## Permissions

The canonical [Claude plugin](../.claude-plugin/plugin.json) requests:

```text
connection account:read usage:read pull_requests:read review repositories:read security:read security:write automations:write knowledge:write
```

When a client supports selecting OAuth scopes, request only the permissions
needed for your workflow. The full list above includes writes and actions that
can consume usage. To allow only `connection_status`, explicitly request
`scope=connection`. If the client omits the OAuth `scope` parameter, the server
offers `connection` and all supported read and write scopes for approval.
This default excludes the `review` scope for local reviews. Check the consent
screen and approve only the permissions you need. Your Git provider's access
rules still apply. See [CodeRabbit's MCP documentation](https://docs.coderabbit.ai/api/mcp).

These recipes use each host's documented configuration format. They do not
establish a marketplace listing, a completed OAuth session, or MCP Apps support.

## Amp

Install the canonical skills from this repository with Amp's own installer:

```sh
amp skill add https://github.com/coderabbitai/skills
```

Amp installs project skills under `.agents/skills/`. Add `--global` to install
on the current machine. For a remote connection available across your Amp
clients, use the personal scope:

```sh
amp mcp remote --personal add CodeRabbit https://mcp.coderabbit.ai/ --auth oauth
amp mcp remote --personal login CodeRabbit
```

Choose a workspace scope only if you intend to create a shared configuration.
Amp may reject providers it marks unsupported. Check the requested scopes
before approving sign-in; a successful connection alone does not establish
review-tool access.

Alternatively, merge the supplied [settings](../packaging/hosted-clients/amp.json)
into your local Amp
configuration. Local settings and Amp-hosted remote definitions are distinct
installation paths; choose one.

Sources: [Amp skills](https://ampcode.com/docs/customize/skills),
[MCP configuration](https://ampcode.com/docs/customize/mcp).

## Augment Code

In the Augment extension, open **Settings**, then **MCP > + Add remote MCP**.
Choose **HTTP**, name the server `CodeRabbit`, and enter `https://mcp.coderabbit.ai/`. Use **Authenticate** when Augment requests OAuth. You can also use
**Import from JSON** with the supplied [configuration](../packaging/hosted-clients/augment.json).

In Cosmos, custom MCP configurations are managed in **Settings > Connectors**.
Adding a personal connection does not add CodeRabbit to Augment's public
registry or Easy MCP catalog. Keep connection sharing limited to the intended
users and have each user connect their own CodeRabbit account.

Sources: [extension setup](https://docs.augmentcode.com/setup-augment/mcp),
[remote OAuth](https://www.augmentcode.com/changelog/remote-mcp-authentication),
[Cosmos MCP registry](https://docs.augmentcode.com/cosmos/config-mcp).

## Mastra Code

Merge the [Mastra Code snippet](../packaging/hosted-clients/mastracode.json)
into `.mastracode/mcp.json` for one project or `~/.mastracode/mcp.json` for
all projects. Preserve existing servers. Project settings take precedence
over global entries with the same name. For EU organizations, replace the
US URL with `https://mcp.eu.coderabbit.ai/` before signing in.

**Check the requested permissions.** The snippet sets `oauth.scopes` to
`["connection"]`. In Mastra Code 0.52.1 the authorization link also requested
`read`, `write` and `verify:setup` from the server's sign-in challenge.
For a connection-only check, review the link before opening it.

1. Start Mastra Code from your project with automatic browser launch off.
   On macOS or Linux, run `MASTRA_MCP_OAUTH_NO_BROWSER=1 mastracode`.
2. Run `/mcp`, select `coderabbit` and choose **Authenticate**.
3. Keep the sign-in link private. Before visiting it, verify that it points
   to your region's CodeRabbit MCP server at `/authorize`. In the browser's
   address bar, change `scope=connection+read+write+verify%3Asetup` to
   `scope=connection` if present. Leave every other parameter intact.
   Cancel sign-in if you cannot verify the link or its permissions.
4. Open the link and choose your organization. Proceed only if the consent
   page limits access to checking your account and organization. Leave
   optional permissions unchecked.
5. Return to `/mcp` and confirm that `coderabbit` shows **connected**.
   Ask the agent to call `coderabbit_connection_status` with
   `{"context":"Check the MCP connection"}`. Verify the organization and
   region. Other tools may appear in the list even when the grant only
   allows this check.

See [Mastra Code MCP configuration](https://code.mastra.ai/configuration#mcp-servers)
and [CodeRabbit OAuth scopes](https://docs.coderabbit.ai/api/mcp#choose-scopes).

## T3 Code

1. In **Settings → Tools** on the target environment, check the configured
   servers and **Found in your agents** for CodeRabbit, including entries
   under another name. If the agent already has a working connection for
   your region, reuse it. T3 Code adds servers alongside the agent's own
   configuration. Importing an entry copies it and requires a new sign-in.
2. To add a connection, choose **Add server** in **Tools**. Name it
   `coderabbit` and use `https://mcp.coderabbit.ai/` for US or
   `https://mcp.eu.coderabbit.ai/` for EU. Alternatively, merge the
   [T3 Code snippet](../packaging/hosted-clients/t3code.json) into the
   environment's `~/.t3/userdata/settings.json` (default path). Preserve
   other settings and servers. For EU, replace the US URL before saving.
3. Choose who handles sign-in and select your organization in the browser.
   - **Codex or Claude Code** — Leave **Settings → Labs → MCP gateway** off.
     Start a new agent session and choose **Sign in** when prompted. The
     snippet sets only the server URL. Check the [permissions](#permissions)
     on the consent screen before approving. If you only want to check
     `connection_status`, confirm that the agent requests just
     [`connection`](https://docs.coderabbit.ai/api/mcp#choose-scopes).
     If the permissions differ, cancel sign-in and configure the scopes
     in your agent before trying again.
   - **Shared sign-in** — Enable **Settings → Labs → MCP gateway** to share
     one sign-in across agents that receive the server. This also affects
     other MCP servers in the environment. In **Settings → Tools**, choose
     **Sign in** beside `coderabbit`, then **Open sign-in page**. The
     [gateway](https://github.com/pingdotgg/t3code/blob/v0.1.16/apps/server/src/mcp/McpClientOAuth.ts#L218-L227)
     can request all advertised permissions, including writes. Review the
     requested access before approving. If prompted, paste the browser's
     return URL only into T3 Code's sign-in dialog and choose **Finish sign-in**.
4. In a new session, ask the agent to call `connection_status` on `coderabbit`
   and confirm the organization. Check which tools are available before
   asking for pull requests or a usage report.

T3 Code documents inline MCP Apps for Codex and Claude Code 2.1.301+ on
up-to-date T3 servers. Keep the agent session running to interact with a card.
CodeRabbit card rendering in T3 Code is unverified. If a tool returns text,
use that result without repeating the action to get a card.

See [T3 Code server setup](https://t3.codes/docs/tools) and
[inline MCP Apps](https://t3.codes/docs/html-renders).

## Warp

In Warp, open **Settings > Agents > MCP servers**, choose **+ Add**, and paste
the [configuration](../packaging/hosted-clients/warp.json). Start the server
and complete Warp's OAuth flow. Check the requested permissions as described
above.

For a file-based project configuration, merge the selected snippet into
`.warp/.mcp.json` at the project root. Warp requires approval before starting
project servers. Global `~/.warp/.mcp.json` servers start automatically, so
choose the project file when you want to opt in per project.

Source: [Warp MCP configuration](https://docs.warp.dev/agents/capabilities/mcp/).

## GitHub Copilot CLI

Add the hosted server:

```sh
copilot mcp add --transport http coderabbit https://mcp.coderabbit.ai/
```

Alternatively, merge the supplied [configuration](../packaging/hosted-clients/copilot.json) into
`~/.copilot/mcp-config.json`. Preserve existing servers. Complete sign-in in
Copilot's MCP interface when prompted. The `tools` allowlist and OAuth scopes
are separate: `tools: ["*"]` does not grant permissions or approve tool calls.

### Copilot cloud agent

GitHub's repository-level cloud-agent MCP configuration currently does not
support remote servers that require OAuth. The CLI configuration above cannot
be copied there as a working CodeRabbit connection. GitHub-managed Copilot
connectors are a separate route, and CodeRabbit is not currently in its
published supported-connectors list. Do not place a browser session token or
another product's API key in repository settings to work around this boundary.

Sources: [CLI MCP setup](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-mcp-servers),
[cloud agent configuration](https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/configure-mcp-servers),
[supported connectors](https://docs.github.com/en/copilot/reference/supported-connectors).

## LibreChat

A LibreChat deployment operator can merge the
[configuration](../packaging/hosted-clients/librechat.yaml) into
`librechat.yaml`, then restart the deployment. The snippet uses native OAuth,
dynamic client registration, explicit canonical scopes, and `startup: false`
so authentication belongs to each user. Each user connects through LibreChat's
MCP interface and reviews the requested permissions.

LibreChat also supports experimental deployment-installed Agent Plugins. Their
`mcp.json` schema does not expose LibreChat's OAuth scope settings, so this
recipe keeps the authenticated connection in `librechat.yaml`. Portable skills
can be installed separately by the deployment operator. No shared token or
command hook is needed for the hosted connection.

Sources: [MCP server configuration](https://www.librechat.ai/docs/configuration/librechat_yaml/object_structure/mcp_servers),
[Agent Plugins](https://www.librechat.ai/docs/configuration/agent_plugins).

## Emergent

Emergent has two distinct configuration surfaces. Custom Agents currently
document command-based MCP configuration. Wingman documents hosted HTTP MCP
and accepts an endpoint or standard `mcpServers` JSON, but its custom-server
authentication documentation describes bearer tokens, API keys and headers;
it does not establish the PKCE browser OAuth flow CodeRabbit requires.

The canonical endpoint and skills are available, but a direct hosted
CodeRabbit connection is pending confirmation of compatible OAuth in Emergent.
Do not substitute a REST API key or paste an OAuth session token into chat.

Sources: [Custom Agents](https://help.emergent.sh/custom-agents),
[Wingman custom MCP](https://help.emergent.sh/custom-mcp-integrations).

## LM Studio

Copy the default installation URI into your browser's address bar with LM
Studio installed, then approve opening LM Studio. GitHub strips this custom
protocol from Markdown link targets, so the URI is provided as text.

Add CodeRabbit (US endpoint only):

```text
lmstudio://add_mcp?name=coderabbit&config=eyJ1cmwiOiJodHRwczovL21jcC5jb2RlcmFiYml0LmFpLyJ9
```

Alternatively, merge the [configuration](../packaging/hosted-clients/lmstudio.json) through
**Program > Install > Edit mcp.json**. The URI contains only the server URL.

Adding the entry is separate from authentication. CodeRabbit requires native
OAuth with PKCE and the permissions for your workflow. If your LM Studio
version does not offer that flow, stop at configuration; an API key or manually
copied session token is not a replacement. The published LM Studio guide
documents the link format and remote servers, but does not establish
CodeRabbit OAuth or MCP Apps qualification.

Sources: [LM Studio MCP](https://lmstudio.ai/docs/app/mcp),
[install-link format](https://lmstudio.ai/docs/app/mcp/deeplink).

## Zed discovery

Zed has stopped accepting new MCP extensions while it migrates to the official
MCP Registry. There is no separate discovery submission form documented on its
extension publishing page. Follow the [migration issue](https://github.com/zed-industries/zed/issues/59351)
for availability. Publishing in the official Registry does not itself prove
that a server is already visible in Zed.

Source: [Zed publishing prerequisites](https://zed.dev/docs/extensions/publishing/prerequisites).
