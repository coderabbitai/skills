# Check a task or collect its result

1. Use the original task ID. If necessary, find candidates with
   `list_code_tasks`, respecting pagination and access. Ask which task
   when there are multiple matches. Do not select by recency alone.
2. Read `get_code_task`. Check repository, archived state, task status
   and turn status separately. For a status question, report the current
   state and stop. If input is needed, surface the question to the user.
   Never infer approval or answer on their behalf.
3. Identify the requested turn before attributing a result.
   - For an uncertain start, use `get_code_task_creation` with the original
     repository and request IDs as described in Handoff. A turn listing
     cannot confirm submission. When the creation receipt is available,
     use `creation.initial_turn.start_seq` and `queue_item_id` together
     for the first turn.
   - If returning with only a task ID or looking for a later turn, use
     `list_code_task_turns` with that ID. Follow `next_before_turn_start_seq`
     as `before_turn_start_seq` for older pages as needed. Match the task
     and the requested turn against the available identifiers. Ask if
     ambiguous. If retention prevents a match, explain the gap. Never
     assume the oldest retained turn was the first or guess by recency.
   - Read the matched turn with `get_code_task_turn` using `task_id` and
     its `start_seq` as `turn_start_seq`. A missing response is inconclusive.
     Honor retry delays and report waiting or failed work honestly.
4. Retrieve only the requested result:
   - For a plan, use the confirmed version with `get_code_task_plan`
     (`task_id`, `version`). Check `plan_version` on the task first.
     Do not substitute a newer plan for a requested version, approve
     it or start implementation.
   - For code, use `get_code_task_patch`. A null patch or omitted preview
     does not establish that the task made no changes. A task-wide patch
     may include other turns. Verify the task, base, paths and scope before
     attributing changes to this assignment.
5. Summarize the evidence, checks the worker reported, checks independently
   verified and gaps. Do not claim tests passed based on task status alone.
   Ask before applying changes locally. Never deliver, push, merge, archive
   or start another billed turn as part of fetching results.
