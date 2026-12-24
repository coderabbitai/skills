# Antigravity CLI sandbox recovery

Follow the [shared execution boundary](auth-recovery.md#execution-boundary)
before using this fallback.

Offer this fallback only when the host is identified as Antigravity CLI with the
terminal sandbox enabled, not for host-native CLI sessions or the desktop app.
When discovery or a needed version/help check is denied, hand the following
command to the user to run from their repository in a new terminal session.
Replace `/absolute/path/to/coderabbit` only with a trusted canonical path matching
`^/[A-Za-z0-9._/-]+$`. If unresolved, ask the user for the resolved canonical
absolute path from their terminal and confirmation of its source, not just a
symlink path. For other path characters, stop and link the sandbox permissions
documentation below instead of constructing a permission rule. Keep the prompt literal and
give the original task, active skill and selected scope separately for the user to supply in the new
session. Do not change permissions or relaunch the agent yourself.

Ask the user to run `agy --help` in their host terminal and confirm it lists
`--sandbox`, `--settings` and `--prompt-interactive`. If any flag is unavailable,
stop and link the host documentation below. Do not elevate these diagnostics.

Before handing over the command, ask the user to confirm **both** settings
from the interrupted session. Saved defaults can differ from session overrides.

- For `<confirmed-mode>`, use the active [execution mode](https://antigravity.google/docs/cli/modes/)
  shown in the status bar. Use `"agentMode":""` for confirmed default mode,
  or the exact active value `plan`, `accept-edits` or `auto`.
- For `<confirmed-policy>`, confirm the effective [Tool Permission](https://antigravity.google/docs/settings/?tab=cli#safety-and-permissions),
  including any session-only override. Match it to the `toolPermission` row in
  Google's [Configuration keys (settings.json)](https://antigravity.google/docs/cli/reference/#configuration-keys-settingsjson)
  table. Use only the exact value for that policy. Never infer it from the
  mode or copy arbitrary input into the command.

Stop if either setting is unknown or unsupported, or if restarting would
lose any other session restriction. Explain that the command carries both
settings into this session and adds only a read grant for the verified
executable. It adds no credential-store, network or review-state access.

```sh
agy --sandbox \
  --settings '{"agentMode":"<confirmed-mode>","toolPermission":"<confirmed-policy>","permissions":{"allow":["read_file(/absolute/path/to/coderabbit)"]}}' \
  --prompt-interactive 'Resume my interrupted CodeRabbit task. Ask me for the original task, skill and selected scope before continuing. Preserve setup-only, review-only or existing-findings intent; do not start a new review unless it was requested. Keep version/help sandboxed and follow the active skill and normal per-command approval flow.'
```

If access is still denied, report the error and stop. Do not broaden the grant
or change approval settings. Resume the original skill and requested operation
only after the blocked check succeeds. Use the
[shared auth/review procedure](auth-recovery.md#before-review) only when that
operation requires an authentication check or review. Never add credential
directories to the allowlist or interpret an auth-file `EPERM` as signed out.

Use an interactive session for first-time permissions. A headless permission
denial can exit 0 with no result; require evidence that the requested operation completed, not just the
agent process exit code. If a different skill copy loads, ask the user to run
`agy plugin list --json` in their host terminal and compare it with the reported
skill path before retrying; do not delete user skills. If the recovery command
fails, report and stop.

See Antigravity's [CLI flag reference](https://antigravity.google/docs/cli/reference/#command-line-flags),
[sandbox permissions](https://antigravity.google/docs/sandbox/?tab=cli),
and [headless permission behavior](https://antigravity.google/docs/cli/headless/).
