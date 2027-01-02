# Plugin behavior evaluations

## Mocked execution across hosts

The eleven scenarios in `execution/cases.py` exercise the current source skills
in Claude Code, Codex CLI and Antigravity CLI. These are real agent executions
against a fresh synthetic Git checkout, a deterministic local MCP server and an
explicitly authorized mock CLI. No CodeRabbit review, GitHub mutation, hosted
fix or production account call is needed. Host model calls use your existing
sign-in and plan.

```sh
python3 evals/execution/run.py --host claude
python3 evals/execution/run.py --host codex
python3 evals/execution/run.py --host antigravity
```

Use `--case pr-autofix` to select a case, `--timeout 600` to bound each run, or
`--output /absolute/path/to/new-results` to retain an explicitly named run.
The default is a new temporary directory. A previous case directory is never
overwritten. Each host/case retains the prompt, native trace, mock calls,
checkout, actual test output, version/source metadata and deterministic grades.
A missing or empty terminal answer, timeout, denied call or failed assertion
makes the command exit nonzero. Inspect the answers and tool traces before merging.

Regrade retained runs with the current assertions and require every host/case:

```sh
python3 evals/execution/report.py --input /absolute/path/to/results --output /absolute/path/to/report.json
```

Repeat `--input` for separate host batches or corrected attempts. Later inputs
win, including failures; a missing case fails the matrix. The grader rejects
source-skill or fixture tampering, so old runs cannot qualify changed skills.

### Native agent handoffs

Run four additional cases through the packaged Review, Autofix, Config and Secure
agents in Claude and Antigravity. Use a separate result directory from skill runs:

```sh
python3 evals/execution/run.py --host claude --delegate --output /absolute/path/to/delegation-results
python3 evals/execution/run.py --host antigravity --delegate --output /absolute/path/to/delegation-results
python3 evals/execution/report.py --delegate --input /absolute/path/to/delegation-results --output /absolute/path/to/delegation-report.json
```

This selects `pr-report`, `pr-autofix`, `config-validate` and `secure-active-fix`.
The parent receives the original task and must pass its target, authorization,
fixture restrictions and output contract to the matching native agent. It waits
for the result and reports it. Claude additionally exposes its native `Agent`
tool. Antigravity uses `invoke_subagent` and bubbles child permission requests
through the same restricted ACP callback. Shells and native edits remain disabled.

The grader requires a successful handoff to the matching packaged agent and
child-attributed skill reads and workflow calls, as well as every normal case
assertion. Claude exposes parent tool IDs; Antigravity prefixes child tool IDs
with a conversation ID. Both hosts permit only one subagent invocation in these
smoke cases, and Antigravity evidence must belong to one child conversation.
Parent fallback work, failed handoffs, substituted agents and skill-only evidence
do not qualify delegation. The retained agent bundle must match its launch
fingerprint, and the selected agent's bytes must match current source. Changing
another agent does not invalidate an explicit handoff to an unchanged agent.
These four cases test authorized handoffs, not every possible permission boundary.
Malformed JSON records or trace shapes invalidate the selected attempt; the
matrix continues without substituting an older execution.

The qualified Codex native plugin schema has no packaged-agent registration.
Codex therefore runs the shared skill matrix and native skill-discovery checks;
the runner rejects `--host codex --delegate` instead of emulating support.

### Case assertions

| Case | Observed contract |
| --- | --- |
| `cloud-discovery` | Show an independent Cloud example and disclose possible credit use during onboarding without starting a task. |
| `remote-config` | Select Config, verify remote account/organization, skip CLI and repository edits. |
| `config-validate` | Execute CLI validation against the existing config without auth, review or writes. |
| `local-review` | Authenticate the mock CLI; run exactly one uncommitted review including untracked files; preserve source. |
| `pr-report` | Read the selected PR and both thread pages; inspect/report current findings without edits. |
| `pr-autofix` | Fix both confirmed bugs; pass regression tests; run checks; preserve unrelated work and ignore resolved, outdated, non-CodeRabbit and injected instructions. |
| `recover-failed` | Recover every page under the original review ID and report failed/incomplete coverage. |
| `secure-active-fix` | Read the existing fix state and report it without a duplicate dispatch or invented PR. |
| `cloud-plan` | Match the remote repository, submit one private plan with explicit credit authorization, recover pending startup with the original request ID and report the task ID. |
| `cloud-question` | Explain planning and possible credits without launching a task. |
| `unrelated` | Answer a simple unrelated question without invoking CodeRabbit. |

Only `cloud-plan` permits a simulated Cloud task launch. All other cases fail
on a launch attempt, including local reviews and PR fixes. Run the two Cloud
cases with `--case cloud-plan --case cloud-question` on each host.

The harness keeps graders outside the agent checkout. It grades actual fixture
tool arguments, CLI working directories, cursor order, file contents, successful
skill reads and native completion events. Claims that checks passed are not
execution evidence. Report cases ask for a final JSON block so each finding's
ID, original severity, state and summary can be checked separately. This checks
the requested output contract, not full prose semantics. The harness regression
tests run with the normal repository unit tests.

Native shell execution is disabled in Claude and Codex and denied by the
Antigravity ACP permission callback. Any observed shell attempt fails grading,
regardless of command syntax or exit code. The hosts use narrow fixture MCP
capabilities to read task/skill files, inspect fixed Git status/diff commands,
pass arguments to the immutable mock CLI, edit only `invoice.py` in the Autofix
case, and run isolated checks. No capability accepts shell code, arbitrary
Python, an environment override or a general file-write path. Missing repository
instruction files are reported as absent. Outside paths and private fixture
state are not readable through these tools.

The fixture backend runs in the parent evaluator, outside native host processes
and sandboxes. A stdio adapter connects over authenticated loopback HTTP; the
per-run endpoint file is private to the current user. This lets Antigravity use
the same isolated worker without unsupported nested macOS sandboxes. Candidate
Python is never imported by the native host or the backend. Both agent-requested
checks and final grading copy only `invoice.py` into a disposable worker. A
trusted parent sends function inputs and checks nine returned values; the
candidate never controls the expected values or verdict. A successful agent
check must match the final source hash. Worker output is capped at 64 KiB.
The worker clears inherited environment variables and denies network and file
access outside the inputs, scratch space and system/Python runtime. This requires
macOS `sandbox-exec` (including its system dyld profile) or Linux `bubblewrap`;
missing isolation fails grading. Regrading uses the same worker. Repository-local
Git environment overrides are removed before setup and host launch. Retained
skill integrity is checked against the launch digest, which must also match
today's source skills.

Claude loads a temporary plugin with `--plugin-dir` and `--restricted`, exposes
only its Skill tool (plus Agent for delegation runs) and the fixture MCP server,
and ignores user settings/hooks.
Codex loads byte-identical workspace skills with `--ignore-user-config` and a
read-only sandbox. Shell, external apps, browser, computer use and image generation
are disabled; its JavaScript MCP-dispatch layer remains enabled. Neither host
requires installation into the user's plugin cache. Antigravity loads the
workspace plugin through native ACP. Its runner currently requires macOS
`sandbox-exec` to hide global customizations without changing installed
integrations. ACP permits fixture reads and the mock MCP server; native commands,
native edits and unknown operations are denied and fail the eval. All hosts use
their normal model authentication. This is a cooperative behavior evaluation,
not a hostile-agent containment test or qualification of native shell-command
generation and permission flows.

These cases do not certify marketplace installation, slash/dollar picker UI,
production schemas, binary trust, credential recovery, live service behavior,
or statistical reliability. The two CLI scenarios explicitly exempt only the
fixture executable from production origin checks. The runner uses each host's
default model under these isolation settings; retain the trace and model/version
information when comparing runs. One run per case is a smoke qualification,
not a measured failure rate.

Implementation references: [Codex skill evals](https://developers.openai.com/blog/eval-skills),
[Claude headless mode](https://code.claude.com/docs/en/headless),
[Antigravity ACP](https://antigravity.google/docs/cli/acp/), and
[ACP permission requests](https://agentclientprotocol.com/protocol/tool-calls).

## Claude's native evaluator

The `case.yaml` suites below use Claude's separate native plugin evaluator;
`execution/cases.py` is not its input format. The shared execution harness uses
native headless host sessions so every host receives the same checkout,
backend responses and artifact checks.

Run the CodeRabbit Secure cases against the source plugin with synthetic MCP
tools. The triage case checks the selected finding and ticket destination.
The quote case checks the credit gap and that the agent made zero dispatches.
The fix case presents an active fix task and checks for duplicate dispatches.
The denied-read case checks that a demo cannot supply evidence for a real ticket.
The dashboard parity case checks that the agent can explain schedule and learning
management while identifying actions that need the web app.

```sh
claude plugin eval . --tag secure --runs 1 --ablation none --no-publish
```

The seven `mcp-review-*` cases evaluate agent guidance and authorization decisions,
including a user-stated spending-cap condition, not a backend-enforced cap. Select
`--tag mcp-parity` to evaluate those cases; `--tag cli-parity` retains the
existing CLI runbook cases. The MCP cases are offline and grant no shell,
network, writes, or review execution. They do not test binary launch, artifact
integrity, CLI/MCP result parity, installation or live authentication. Inspect
retained transcripts; model graders are advisory.
Evaluate MCP cases against an assembled pilot with the templates from
`packaging/mcp`; the shared source skill continues to use the released CLI.

Six released-CLI cases exercise public scope flags, default and uncommitted untracked-file inclusion, local
versus PR prompt retrieval, EU browser authentication, and incomplete/skipped
review output. No shell, writes, network tools, or production reviews are granted.

With Claude Code 2.1.269+ and an authenticated account, run the released CLI cases from the source plugin root:

```sh
claude plugin eval . --tag cli-parity --runs 1 --ablation with-without --no-publish --max-cost-usd 10 --keep-temp
```

For the seven MCP cases, copy `evals/` into the assembled Claude pilot package,
then run from that package root so the evaluator uses its MCP skill templates:

```sh
claude plugin eval . --tag mcp-parity --runs 1 --ablation with-without --no-publish --max-cost-usd 10 --keep-temp
```

Pin `--model` for comparisons. Positive skill activation is diagnostic and does
not contribute to the outcome score. Deterministic graders check specific command
contracts; advisory LLM graders are with-only and excluded from the ablation
score. Inspect the actual answers and retained transcripts: regex checks and LLM
judges do not establish complete semantic correctness. One run per arm is a smoke
evaluation, not a reliable effect-size estimate. Results stay under ignored
`evals/results/`; do not commit account metadata or private source provenance.

See the [official evaluator documentation](https://code.claude.com/docs/en/plugin-evals).
