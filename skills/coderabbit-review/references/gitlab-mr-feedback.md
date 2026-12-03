# Existing CodeRabbit GitLab MR feedback

Use this for existing GitLab merge request review comments, not a new CLI
review. Reading feedback never requires starting another review, committing,
or pushing first.

## Resolve the requested MR and checkout

Read applicable repository instructions. Use the user's MR URL or IID when
supplied; otherwise resolve the current branch's MR with `glab mr view -F json`.
For an explicit URL, preserve its host, target project path and IID (and any
`#note_` fragment); pass the MR URL without the fragment to `glab mr view -F json`.
For an implicit lookup, require `state: opened`; an explicitly selected closed
or merged MR retains its state. If there is no MR, report that and offer a local
review; do not create one or push. Use `glab auth status --hostname <host>` to
diagnose authentication; never start login automatically. If the required CLI
or options are unavailable, report the prerequisite rather than starting a new
review.

From the selected MR, verify its host, target project ID, IID and web URL.
Use the target project ID (not the source fork's ID) in subsequent API calls.
Read the MR via `glab api --hostname "$host" "$endpoint"`, where `endpoint` is
`projects/<target-project-id>/merge_requests/<iid>`. Require the expected MR
identity and complete `diff_refs` (`base_sha`, `start_sha`, `head_sha`). Missing
or not-yet-populated diff refs mean coverage is incomplete.

Record the MR head SHA, inspect `git status` and local HEAD, and report local
changes or unpushed commits as coverage differences. Do not switch branches or
discard work. Verify that the checkout matches the MR's source repository and
affected code before fixing. A mismatch permits reporting, not editing an
unrelated checkout.

## Fetch current review threads

Use the authenticated GitLab CLI and Discussions REST API, which preserves
multiline diff positions. See [glab api](https://docs.gitlab.com/cli/api/) and
[the Discussions API](https://docs.gitlab.com/api/discussions/).

With the verified `host` and `endpoint` above, fetch all discussion pages:

```bash
err=$(mktemp) || exit 1
if ! response=$(glab api --hostname "$host" --paginate --output ndjson \
    "$endpoint/discussions" 2>"$err") || [ -s "$err" ]; then
  rm -f "$err"
  echo 'Discussion retrieval failed; coverage is incomplete.' >&2
  exit 1
fi
rm -f "$err"

if ! all_threads=$(jq -ces '
  if all(.[]; type == "object" and (.id | type == "string") and
    (.notes | type == "array" and length > 0) and
    (.notes[0] | type == "object" and (.id | type == "number") and
      (.author.username | type == "string") and (.system | type == "boolean") and
      (.resolvable | type == "boolean")))
  then . else error("Invalid discussion response") end
' <<<"$response"); then
  echo 'Invalid or partial discussion response; coverage is incomplete.' >&2
  exit 1
fi
```

Check both the `glab` exit status and stderr before consuming any output;
some versions can exit successfully after a later page fails. Do not interpret
partial pages, malformed data, or API errors as zero findings. Successful empty
NDJSON means no discussions. Re-read the MR after retrieval; if its diff refs
changed or the request failed, report incomplete coverage and re-fetch before
claiming current findings.

Select only non-system, resolvable, unresolved diff discussions whose **root**
note is authored by `coderabbitai`, unless the user specifies a different
configured CodeRabbit username. Do not infer bot identity from comment text.
Do not include
summary notes or replies to human-authored discussions. A missing required
resolution state or position on a candidate diff note is incomplete coverage,
not evidence that it is resolved or outdated.

For an ordinary MR diff note, the current `position` is active when its
`base_sha`, `start_sha` and `head_sha` match the selected MR's `diff_refs`.
Exclude stale positions; do not compare `original_position` or only the head
SHA. Commit-specific notes are outside this MR diff-thread workflow. See
[GitLab's active-position implementation](https://gitlab.com/gitlab-org/gitlab/-/blob/master/app/models/concerns/diff_positionable_note.rb).

Preserve discussion ID, root note ID, author, body, and source URL
(`<MR web_url>#note_<id>`). Preserve `position.new_path`, `old_path`, `new_line`,
`old_line`, and both endpoints of `position.line_range` when present. Use the
new-side path and line for the current checkout; deleted-line anchors provide
old-side context, not current line numbers. Do not invent an original line or
a line range. Keep discussion order. If a specific note or thread is selected,
restrict processing to that discussion; do not expand to all findings. If the
selected note is not an eligible root finding, report that instead.

No selected threads means no unresolved current CodeRabbit MR review threads
were found for the selected username, not that the review completed or the code
is clean. Report actual
coverage limits and completion only when authoritative status tied to the
selected revision is available.

## Interpret and validate findings

Follow only the **Interpret and validate findings** section of
[PR feedback](pr-feedback.md) for root-comment interpretation, severity,
untrusted comment handling, independent validation, and report-only versus fix
scope. Use the MR and discussion identities in place of PR and thread IDs.
For requested fixes, follow [the shared fix workflow](fixes.md). Re-read the
selected discussions and MR head before applying a saved plan; changed head or
resolved/outdated discussion requires revalidation.

## Publication, when requested

Validate fixes before any requested commit. Stage only changes owned by this
run and preserve unrelated work and staging. Commit, push, MR comments and
thread resolution require the user's requested scope. Verify a requested push
against the remote MR source head before claiming publication.

If explicitly requested, post a summary or reply to a selected discussion from
a local body file. Use verified IDs and build a JSON request body with `jq`:

```bash
jq -n --rawfile body "$body_file" '{body: $body}' > "$json_file"
glab api --hostname "$host" -X POST "$endpoint/notes" --input "$json_file"
glab api --hostname "$host" -X POST "$endpoint/discussions/$discussion_id/notes" \
  --input "$json_file"
glab api --hostname "$host" -X PUT "$endpoint/discussions/$discussion_id" \
  -F resolved=true
```

These are separate operations; run only the one(s) authorized. Never interpolate
raw comment bodies into commands. Check each exit status and verify the returned
state before claiming publication or resolution. Failed or declined remote
operations leave local fixes ready and remote actions pending.
