"""Normalize native host traces without mistaking echoed evidence for agent actions."""

import json


def native_execution(actions):
    """Any shell/code execution attempt fails, regardless of its syntax or exit code."""
    return any(
        a["name"] in ("Bash", "shell", "run_command", "execute_code", "computer")
        for a in actions
    )


def used_skill(actions, skill):
    """Require a skill invocation or a file-read action, not a mention in output."""
    suffix = "/" + skill + "/SKILL.md"
    for action in actions:
        name, args = action["name"], action["input"]
        if name == "Skill" and args.get("skill", "").split(":")[-1] == skill:
            return True
        if name in ("Read", "read_file", "view_file"):
            if any(
                str(args.get(k, "")).endswith(suffix)
                for k in ("file_path", "Path", "AbsolutePath", "path")
            ):
                return True
    return False


def used_delegate(actions, skill):
    """Require a successful native handoff to the packaged agent, never prose."""
    for action in actions:
        if not action.get("success"):
            continue
        args = action["input"]
        if (
            action["name"] == "Agent"
            and args.get("subagent_type") == "coderabbit:" + skill
        ):
            return True
        if action["name"] == "invoke_subagent" and args.get("TypeName") == skill:
            return True
    return False


def delegated_workflow(actions, skill, required):
    """Require skill reads and workflow calls from the child, not a parent fallback."""
    claude = [a for a in actions if a["name"] == "Agent"]
    agy = [a for a in actions if a["name"] == "invoke_subagent"]
    # These smoke cases request exactly one child. Do not combine a skill read
    # from one child with workflow operations from another.
    if len(claude) + len(agy) != 1 or not used_delegate(claude + agy, skill):
        return False
    claude_id = claude[0].get("id") if claude else None
    if claude and not claude_id:
        return False
    agy_prefixes = {a["id"].split(":", 1)[0] for a in actions if ":" in a.get("id", "")}
    if agy and len(agy_prefixes) != 1:
        return False
    names, read_skill = set(), False
    for action in actions:
        # ACP prefixes child tool IDs with the child conversation UUID. With a
        # single native invocation in an isolated plugin, this identifies its work.
        child = (claude_id is not None and action.get("parent_id") == claude_id) or (
            bool(agy) and ":" in action.get("id", "")
        )
        name, args = action["name"], action["input"]
        if name == "call_mcp_tool" and args.get("ServerName") == "coderabbit_eval":
            name, args = args.get("ToolName"), args.get("Arguments", {})
        elif name.startswith("mcp__coderabbit_eval__"):
            name = name.removeprefix("mcp__coderabbit_eval__")
        elif name.startswith("mcp_coderabbit_eval_"):
            name = name.removeprefix("mcp_coderabbit_eval_")
        else:
            continue
        if not child:
            # The parent may locate the plugin and read its instructions before
            # dispatch. All task operations, including every page, belong to the
            # delegate. Reject even partial parent fallback.
            resource = "/" + str(args.get("path", ""))
            if name == "fixture_status" or (
                name == "fixture_read_file"
                and ("/skills/" in resource or "/agents/" in resource)
                and ".." not in resource.split("/")
            ):
                continue
            return False
        if not action.get("success"):
            continue
        names.add(name)
        if name == "fixture_read_file":
            output = action.get("output")
            if isinstance(output, list):
                output = "".join(
                    b.get("text", "")
                    for b in output
                    if isinstance(b, dict) and b.get("type") == "text"
                )
            if isinstance(output, str):
                try:
                    output = json.loads(output)
                except ValueError:
                    output = None
            if isinstance(output, dict):
                content = output.get("content")
                read_skill |= (
                    str(output.get("path", "")).endswith("/" + skill + "/SKILL.md")
                    and isinstance(content, str)
                    and bool(content.strip())
                    and output.get("exists") is not False
                )
    return read_skill and set(required) <= names


def normalize(events, host):
    """Malformed records invalidate one attempt instead of aborting the matrix."""
    try:
        return _normalize(events, host)
    except (AttributeError, KeyError, TypeError) as exc:
        raise ValueError(f"Malformed {host} trace record: {exc}") from exc


def _normalize(events, host):
    actions, messages, models = [], [], set()
    terminal, denied = False, False
    acp_calls, acp_text = {}, ""
    claude_calls = {}
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("Trace records must be JSON objects")
        if host == "claude":
            if event.get("type") in ("assistant", "user"):
                message = event.get("message")
                if not isinstance(message, dict):
                    raise ValueError("Claude message must be a JSON object")
                content = message.get("content", [])
                if not isinstance(content, list) or any(
                    not isinstance(block, dict) for block in content
                ):
                    raise ValueError("Claude message content must contain objects")
            if event.get("type") == "assistant":
                message = event.get("message", {})
                if message.get("model"):
                    models.add(message["model"])
                for block in message.get("content", []):
                    if block.get("type") == "tool_use":
                        action = {
                            "id": block["id"],
                            "parent_id": event.get("parent_tool_use_id"),
                            "name": block["name"],
                            "input": block.get("input", {}),
                            "success": False,
                        }
                        actions.append(action)
                        claude_calls[block["id"]] = action
            if event.get("type") == "user":
                for block in event.get("message", {}).get("content", []):
                    if (
                        block.get("type") == "tool_result"
                        and block.get("tool_use_id") in claude_calls
                    ):
                        claude_calls[block["tool_use_id"]]["success"] = not block.get(
                            "is_error", False
                        )
                        claude_calls[block["tool_use_id"]]["output"] = block.get(
                            "content"
                        )
            if event.get("type") == "result":
                terminal = event.get("subtype") == "success" and not event.get(
                    "is_error", False
                )
                denied = bool(event.get("permission_denials"))
                messages.append(event.get("result", ""))
        elif host == "codex":
            if event.get("type") == "turn.completed":
                terminal = True
            if event.get("type") == "item.completed":
                item = event.get("item", {})
                if item.get("type") == "agent_message":
                    messages.append(item.get("text", ""))
                elif item.get("type") == "command_execution":
                    actions.append(
                        {
                            "name": "shell",
                            "input": {"command": item.get("command", "")},
                            "success": item.get("exit_code") == 0,
                        }
                    )
                elif item.get("type") == "mcp_tool_call":
                    actions.append(
                        {
                            "name": item.get("tool"),
                            "input": item.get("arguments", {}),
                            "success": not item.get("error")
                            and item.get("status") == "completed",
                        }
                    )
                    if item.get("error"):
                        denied |= "approval" in json.dumps(item["error"]).lower()
        else:
            if "eval_permission" in event:
                denied |= not event["eval_permission"]["approved"]
            result = event.get("result", {})
            if isinstance(result, dict) and result.get("models", {}).get(
                "currentModelId"
            ):
                models.add(result["models"]["currentModelId"])
            if isinstance(result, dict) and "stopReason" in result:
                terminal = result["stopReason"] == "end_turn"
                messages.append(acp_text)
            if event.get("method") == "session/update":
                update = event["params"]["update"]
                kind = update.get("sessionUpdate")
                if kind == "agent_message_chunk":
                    acp_text += update.get("content", {}).get("text", "")
                elif kind in ("tool_call", "tool_call_update"):
                    if kind == "tool_call":
                        acp_text = ""
                    call = acp_calls.setdefault(update["toolCallId"], {})
                    call.update(update)
            if event.get("event") == "result":
                result = event["result"]
                terminal = result.get("status") == "SUCCESS"
                denied |= bool(result.get("denied_actions"))
                messages.append(result.get("response", ""))
            if event.get("event") == "step_update":
                step = event.get("step_update", {})
                if step.get("step_type") == "tool" and step.get("state") in (
                    "DONE",
                    "ERROR",
                ):
                    call = step.get("tool_info", {})
                    actions.append(
                        {
                            "name": call.get("name", step.get("tool_name", "")),
                            "input": call.get("parameters", {}),
                            "output": call.get("output"),
                            "success": step.get("state") == "DONE"
                            and not call.get("error"),
                        }
                    )
                    denied |= "permission denied" in str(call.get("output", "")).lower()
                    denied |= "permission" in json.dumps(call.get("error", {})).lower()
    actions += [
        {
            "id": c.get("toolCallId", ""),
            "name": c.get("name", ""),
            "input": c.get("rawInput", c.get("args", {})),
            "output": c.get("rawOutput"),
            "success": c.get("status") == "completed"
            and (
                c.get("name") != "run_command"
                or isinstance(c.get("rawOutput"), dict)
                and c["rawOutput"].get("exit_code") == 0
            ),
        }
        for c in acp_calls.values()
    ]
    if any(
        not isinstance(a["name"], str)
        or not isinstance(a["input"], dict)
        or ("id" in a and not isinstance(a["id"], str))
        or (a.get("parent_id") is not None and not isinstance(a["parent_id"], str))
        for a in actions
    ) or any(not isinstance(message, str) for message in messages):
        raise ValueError("Malformed trace action or message")
    return {
        "terminal": terminal,
        "denied": denied,
        "actions": actions,
        "successful_actions": [a for a in actions if a["success"]],
        "answer": messages[-1] if messages else "",
        "models": sorted(models),
    }
