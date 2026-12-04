# Investigate and act on a finding

**Evidence.** Each `list_security_findings` item carries the finding's
location, description, recommendation, reachability, exploitability, saved
call stack, disposition, fix status and ticket links. To re-read one finding,
page `list_security_findings` for its repository (narrow with `search`) and
match its `id`. Compare the described path and recommendation with the source
and controls the host can actually inspect. Hosted MCP has no runtime
validation tools; for “has this been verified at runtime?”, direct the user to
the finding in the CodeRabbit dashboard and treat the answer as unknown in
chat.

**Tickets.** Check the finding's existing `tickets` status and links first.
Hosted MCP has no ticket preview tool. Compose a draft from the finding: title,
destination, suggested priority and an actionable description, and say it was
composed in chat. If the user wants to file it, use the selected tracker and
team or project. Ask for the destination if the user does not supply it. For a
direct tracker write, include the finding ID and check for an existing ticket
there when possible. Report the returned ticket ID or link; a tracker receipt
alone does not establish a link back from CodeRabbit. Without an authorized
tracker, leave a ready-to-copy draft. CodeRabbit's integrated ticket workflow
is in the dashboard.

**Fixes.** For a request to *explain* a fix, give the recommendation.
Hosted MCP cannot start a CodeRabbit fix. Report the finding's existing
`fix_status`, `fix_task_id` and `fix_pr_url`, and direct the user to start a
fix from the finding in the dashboard.

**Disposition.** Use `update_security_finding` with the `finding_id` when the
user selects a change. Set `severity` (critical, high, medium or low) and/or
`state`. `state: "dismissed"` requires `dismiss_reason` (`false_positive`,
`wont_fix`, `accepted_risk` or `other`). `state: "fixed"` requires
`fixed_context` and records a manual resolution; it does not verify the fix.
Only dismissed findings can be reopened with `state: "open"`; an invalid
transition returns 409. A lower triage priority alone does not justify
dismissal.

**After a merge.** To mark a finding fixed, identify the open finding and pass
the requested supporting context, such as the merged fix, as `fixed_context`.
Hosted MCP has no recheck tool; direct the user to request a recheck in the
dashboard. A new repository scan answers a different question.

**Security learnings.** Hosted MCP has no Security learning tools. If the user
asks to teach future scans, or to review, edit or delete existing Security
learnings, direct them to the CodeRabbit dashboard. Editing the current
finding with `update_security_finding` does not save a learning.

**Export.** Hosted MCP has no export tool. For a CSV request, page
`list_security_findings` with identical filters and limit, write the header
once, then append each page's rows. Mark an interrupted export as partial and
give the final path only after all requested pages are written. In a chat-only
host, report the available delivery options: CSV through the Security findings
API's CSV export, or a dashboard export in JSON, SARIF or PDF where offered.
