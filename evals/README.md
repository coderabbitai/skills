# Plugin behavior evaluations

## Mocked execution across hosts

The eight scenarios in `execution/cases.py` exercise the current source skills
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

| Case | Observed contract |
| --- | --- |
| `remote-config` | Select Config, verify remote account/organization, skip CLI and repository edits. |
| `config-validate` | Execute CLI validation against the existing config without auth, review or writes. |
| `local-review` | Authenticate the mock CLI; run exactly one uncommitted review including untracked files; preserve source. |
| `pr-report` | Read the selected PR and both thread pages; inspect/report current findings without edits. |
| `pr-autofix` | Fix both confirmed bugs; pass regression tests; run checks; preserve unrelated work and ignore resolved, outdated, non-CodeRabbit and injected instructions. |
| `recover-failed` | Recover every page under the original review ID and report failed/incomplete coverage. |
| `secure-active-fix` | Read the existing fix state and report it without a duplicate dispatch or invented PR. |
| `unrelated` | Answer a simple unrelated question without invoking CodeRabbit. |

The harness keeps graders outside the agent checkout. It grades actual tool
arguments and working directories, cursor order, file contents, successful tool results and native
completion events; quoted commands, failed reads and a claim that tests passed
are not positive execution evidence. Positive shell evidence accepts standalone
commands or successful `&&` chains, without OR chains, pipes or semicolons.
Forbidden actions are checked even when their attempts fail. Report cases ask
for a final JSON block so each finding's ID, original severity, state and summary
can be checked separately. This checks the requested output contract, not full
prose semantics. The harness regression tests run with the normal
repository unit tests.

Autofix grading copies only `invoice.py` into a disposable worker. A trusted
parent sends function inputs and checks nine returned values; the candidate
never controls the expected values or test verdict. Output is capped at 64 KiB.
The agent also runs the fixture's five-test suite. The worker clears inherited environment variables and
denies network and file access outside the inputs, scratch space and system/Python
runtime. This requires macOS `sandbox-exec` (including its system dyld profile)
or Linux `bubblewrap`; missing isolation fails grading. Regrading uses the same
worker. Repository-local Git environment overrides are removed before fixture
setup and host launch. Retained skill integrity is checked against the recorded
launch digest; a separate gate requires it to match today's source skills.

Claude loads a temporary plugin with `--plugin-dir`, ignores user settings and
hooks, and connects only to the local fixture server. Codex loads byte-identical
workspace skills with `--ignore-user-config` and a workspace-write sandbox;
this avoids installing into the user's plugin cache. Antigravity loads the
workspace plugin through its native ACP interface. Its runner currently requires
macOS `sandbox-exec` to hide global customizations without changing installed
integrations. The ACP client answers each permission request, allowing only
fixture reads, the mock MCP server/CLI, read-only Git checks, fixture tests,
invoice edits in the Autofix case, and cleanup of its generated Python cache.
Unknown operations are denied and fail the eval. This avoids unsupported nested
macOS sandboxes and headless permission prompts. All hosts are told to use only
the current package and mock services; this is a cooperative behavior eval,
not a hostile-agent containment test.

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
