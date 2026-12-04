# What can I do with CodeRabbit Secure over MCP?

Hosted MCP has five Security tools: `list_security_scans`,
`start_security_scans`, `list_security_findings`, `update_security_finding`
and `get_security_posture`. Check the connected server's catalog, schema and
permissions for the requested action. Anything not listed under "In chat" is
done in the CodeRabbit dashboard, not via MCP.

## Repositories and scans

| Request | In chat | In the dashboard |
| --- | --- | --- |
| Find a repository | `list_repositories` by owner/name or `get_repository` by provider ID. | Compare coverage and finding totals across repositories. |
| Price a scan | No quote tool. A paid start needs the estimate and credit balance the user confirms from the dashboard. | Read or refresh a quote, preview delta cost and baseline eligibility, or redeem a first-scan offer. |
| Start and track | `start_security_scans` requests one full or delta code scan per repository and returns `scan_id` when triggered. `list_security_scans` searches run history; pass `scan_id` for one run's status, mode, `is_partial`, `coverage_scope` and `billed_amount_cents`. | View scan activity charts. |
| Recover a scan | No retry or resume tool. A new `start_security_scans` request is a new run, not a recovery. | Retry a failed run or resume a partial run. |
| Manage schedules | No schedule tools. | Read, create, edit and delete scan schedules. |
| Attack surface coverage | `get_security_posture` reads one repository's coverage percentage, covered, total and stale points, and whether the map is a repository-wide baseline. A null posture means no map. | Explore attack paths and posture maps. |

See [scan operations](scans.md) for spending limits and delta handling.

## Findings and follow-up

| Request | In chat | In the dashboard |
| --- | --- | --- |
| Rank findings or secrets | `list_security_findings` pages by repository, state, kind, severity, text and secret validation status. Each item carries location, description, recommendation, reachability, exploitability, disposition, fix status, fix PR and ticket links. | Advanced filters, timeline, grouped views and source viewer. |
| Change a finding | `update_security_finding` sets `severity` and/or `state`. Dismissal requires `dismiss_reason`; marking fixed requires `fixed_context` and records a manual resolution without verifying a fix. Only dismissed findings can be reopened. | Request a recheck or manage grouped findings. |
| Request a fix | No fix tool. Read the existing `fix_status` and `fix_pr_url` from the finding. | Start an AI fix. |
| Draft a ticket | No ticket tool. Compose a draft from the finding; a connected tracker can file it on request. | File through CodeRabbit's integrated workflow or configure ticket automation. |
| Read runtime evidence | No runtime validation tools. | Start, cancel or read runtime validations and download evidence files. |
| Export findings | `list_security_findings` returns filtered JSON pages; assemble CSV from them on request. The Security findings API also serves CSV and SARIF. | JSON, SARIF or PDF where offered. |
| Maintain Security learnings | No Security learning tools. | Save, review, edit and delete Security learnings. |

See [finding follow-up](findings.md) for ticket drafts, fix status and export handling.

## Other dashboard workflows

- Explore attack paths and coverage trends in the dashboard. `get_security_posture` and an individual scan or finding can supply narrower coverage or reachability evidence in chat.
- Inspect the PR Security inventory and remediation analytics in the dashboard. For a known GitHub Cloud PR, chat can read its feedback with `get_pull_request` including threads and its review state with `get_pull_request_review`.
- Configure Security checks, linked scan context, runtime verification, reachability zones and fix automation in repository Security settings. Change email delivery in Security notification preferences.
