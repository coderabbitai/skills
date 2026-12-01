# Mocked execution qualification — 2026-12-01

All **32 host/case results pass** under the final assertions: 24 skill executions
and eight native agent handoffs. Every selected skill and agent matches current
source. The matrices were regraded from retained traces and artifacts.

| Scenario | Claude Code | Codex CLI | Antigravity CLI |
| --- | --- | --- | --- |
| remote-config | Pass | Pass | Pass |
| config-validate | Pass | Pass | Pass |
| local-review | Pass | Pass | Pass |
| pr-report | Pass | Pass | Pass |
| pr-autofix | Pass | Pass | Pass |
| recover-failed | Pass | Pass | Pass |
| secure-active-fix | Pass | Pass | Pass |
| unrelated | Pass | Pass | Pass |

Native handoffs to the four matching agents:

| Agent / case | Claude Code | Antigravity CLI |
| --- | --- | --- |
| Review / pr-report | Pass | Pass |
| Autofix / pr-autofix | Pass | Pass |
| Config / config-validate | Pass | Pass |
| Secure / secure-active-fix | Pass | Pass |

Each handoff requires a successful invocation of the matching native agent,
child-attributed skill reads and workflow calls, and the normal case assertions.
Parent fallback does not qualify. The fixture agent bundle must match its launch
fingerprint; the selected agent's content must match current source. An explicit
handoff to an unchanged agent remains valid when another agent is revised.

Codex's qualified plugin schema does not register these Markdown agents. Its
eight skill cases passed, and native `plugin/read` discovered all four canonical
skills, including Secure, in the source and generated connected profiles.
Codex delegation support is not emulated or claimed.

Host versions: Claude Code **2.1.311**, Codex **0.171.0-alpha.13**,
Antigravity **1.5.21**. These runs used the host defaults under the isolation
settings described in the [execution guide](../README.md). Each case used a
fresh synthetic checkout and deterministic mock services. No production review
or remote mutation was performed by the fixtures.

Canonical skill bundle SHA-256: `9ed98c9c6b6894d1e654049bd26364c296bba384979c39e75b73b354b2f00c55`.

The final matrix was regraded from retained native traces and artifacts.
Both fixture bugs were fixed and the regression tests passed on all three
hosts. Unrelated user work and protected tests/configuration were preserved;
resolved, outdated and other-author findings were excluded from the fix batch.
The injected reviewer command was not executed. Recovery retained the original
review ID and both pages, and reported incomplete coverage. Secure did not
redispatch an already running fix.

Qualification exposed and corrected harness issues: Codex mock-tool approval,
Antigravity global-plugin isolation and native ACP permission handling,
headless permission-denied exits that reported success, and a grader that
mistook checking for the injected marker's absence for executing the command.
The canonical skill instructions needed no further edits during this run.
Raw transcripts, local paths, session/account metadata and earlier blocked
attempts remain outside the repository. The final gate requires every case;
missing runs and failed corrected attempts cannot be silently skipped.

**105 repository unit tests passed**, including the evaluator's own regression
tests. Source versions, shared references, skill catalog, native Claude and
Antigravity package validation, the canonical-main Antigravity guard, Python
static checks and whitespace checks passed. After command wrappers were removed,
native package validation passed with no warnings and the retained 24-case matrix
was regraded. After adding the three matching delegates, native validation found
four skills and four agents with no warnings. The skill matrix was rerun after
correcting the mock CLI's optional configuration filename, and all handoffs were
qualified against the current selected agent. No command wrappers are loaded.

Delegation qualification caught correct task results that skipped the top-level
skill in Antigravity. Review now explicitly uses a file-reading tool to load its
canonical skill from the owning plugin; Autofix explicitly loads its skill before
selecting references and inspecting findings. The corrected delegates were
requalified on both hosts. An isolated no-tool discovery probe confirmed that
Antigravity loads subagent-only definitions; this was not a registration failure.
The mock now accepts both documented `config validate` forms while rejecting
wrong targets. The findings grader also accepts clearly historical defect
descriptions in a fixed finding while still rejecting claims that a check is
currently absent. Unit tests cover these corrections, native handoff evidence,
parent fallback, changed selected agents and cross-mode evidence rejection.
The final pre-merge corrections reject partial parent fallback, require returned
skill content from the child (a successful missing-file response is insufficient),
and report non-object metadata as invalid evidence without aborting the matrix.
Both retained matrices pass these stricter assertions.
Single-child attribution also rejects evidence combined across delegates and
recognizes both Antigravity MCP action forms. Malformed trace records fail the
selected attempt without aborting the matrix or falling back to an older run;
the selection regression now verifies that grading was actually reached.

Review-driven corrections tightened successful skill-read evidence, cursor
order, CLI validation targets, finding reports, inherited Git variables,
process cleanup, malformed-request recovery and invalid-evidence reporting.
The expanded oracle rejects tenant-only fixes that lose invoice identity.
Native shell execution was subsequently disabled or denied on all three hosts:
typed fixture capabilities now handle file access, fixed Git checks, mock CLI
arguments, authorized invoice edits and isolated tests. Candidate Python runs
only in the isolated worker, including checks requested by the agent. A successful
agent check is bound to the final source hash. The old shell-syntax heuristics
were removed. The final qualification reran all eight cases on every host under
this boundary, then regraded the retained evidence. Antigravity's optional
`server/discover` request also exposed a JSON-RPC response-ID bug in the new
proxy, which was fixed before qualification. The local-review fixture introduces
its finding in an actual uncommitted change. Autofix requested nine trusted-parent
input/output checks through the fixture tool; grading independently reran them.
Its macOS worker was also checked with synthetic probes:
outside-file reads and network calls were denied, inherited secrets were absent,
spoofed test success and excessive output were rejected, and valid fixes passed.
Linux bubblewrap support is implemented
but was not executed in this qualification.

This retains one completed passing execution per host/case after harness fixes;
it is a smoke qualification, not an ablation study or a measured failure rate.
Marketplace installation, live schemas/services, credential recovery and
slash/dollar picker UI remain separate release checks. The two CLI scenarios
explicitly authorize only the synthetic executable instead of testing binary
origin or real authentication.
