# Estimate, run and follow a Deep Scan

**Status or cost.** Use `list_security_scans` for history; pass `scan_id` for
one run. Report `status`, `scan_mode`, `is_partial`, `coverage_scope` and
`billed_amount_cents` when returned. A null billed amount is unknown, not
zero. Convert cents to currency. Hosted MCP has no quote tool: for a price
before a scan, direct the user to the scan quote in the CodeRabbit dashboard.
An estimate cannot establish the price of a delta or promise a final bill.

**Start.** Confirm the intended repository and full or delta mode from the
request. Delta requires an eligible completed full scan. Never silently
upgrade to a full scan. Use `start_security_scans` only for the requested
repository with `repository_id`, `targets: ["code"]` and `scan_mode`. Pass
the user's cap as `spend_limit_cents` and leave `allow_cap_overage` unset
unless explicitly authorized. For a paid start, supply
`paid_usage_confirmation` (`estimateCents`, `creditCents`) only after a
billing admin explicitly approves the charge, using the estimate and credit
balance the user confirmed from the dashboard. If asked what they may pay
beyond credits, subtract the credits from the estimate (floor at zero) and
label the result an estimate. If the requested spending condition cannot be
represented or verified, explain why before dispatch. Report the returned
`status` (`triggered`, `skipped`, `blocked`, `not_found` or `failed`) and any
`blocked_reason`. Triggered means accepted, not completed; follow it with
`list_security_scans` and the returned `scan_id`.

**Recovery.** After a timeout or an uncertain start, inspect
`list_security_scans` before any retry. Hosted MCP cannot retry or resume a
failed or partial run; direct the user to the dashboard. A new
`start_security_scans` request is a new, separately billed run.

**Schedules.** Hosted MCP has no schedule tools. Reading, creating, editing
and deleting scan schedules is done in the CodeRabbit dashboard.
