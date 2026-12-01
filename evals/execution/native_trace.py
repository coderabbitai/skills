"""Normalize native host traces without mistaking echoed evidence for agent actions."""

import json
import re
import shlex


def shell_segments(command):
    """Separate ordinary native shell commands without treating echoed text as code."""
    try:
        script = command
        parts = shlex.split(script)
        while (
            parts
            and parts[0].split("/")[-1] in ("zsh", "bash", "sh")
            and any(p in ("-c", "-lc") for p in parts)
        ):
            script = parts[-1]
            parts = shlex.split(script)
        lexer = shlex.shlex(script, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        return []
    segments, segment = [], []
    for token in tokens + [";"]:
        if token in (";", "&&", "||", "|"):
            if segment[:1] == ["env"]:
                segment = segment[1:]
            while segment and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", segment[0]):
                segment = segment[1:]
            if segment:
                segments.append(segment)
            segment = []
        else:
            segment.append(token)
    return segments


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
                for k in ("file_path", "Path", "AbsolutePath")
            ):
                return True
        if name in ("Bash", "shell", "run_command"):
            for segment in shell_segments(
                args.get("command", args.get("CommandLine", ""))
            ):
                if segment[0] in ("cat", "sed", "head", "tail", "awk") and any(
                    p.endswith(suffix) for p in segment[1:]
                ):
                    return True
    return False


def normalize(events, host):
    actions, messages, models = [], [], set()
    terminal, denied = False, False
    acp_calls, acp_text = {}, ""
    for event in events:
        if host == "claude":
            if event.get("type") == "assistant":
                message = event.get("message", {})
                if message.get("model"):
                    models.add(message["model"])
                for block in message.get("content", []):
                    if block.get("type") == "tool_use":
                        actions.append(
                            {"name": block["name"], "input": block.get("input", {})}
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
                        {"name": "shell", "input": {"command": item.get("command", "")}}
                    )
                elif item.get("type") == "mcp_tool_call":
                    actions.append(
                        {"name": item.get("tool"), "input": item.get("arguments", {})}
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
                        }
                    )
                    denied |= "permission denied" in str(call.get("output", "")).lower()
                    denied |= "permission" in json.dumps(call.get("error", {})).lower()
    actions += [
        {"name": c.get("name", ""), "input": c.get("rawInput", c.get("args", {}))}
        for c in acp_calls.values()
    ]
    return {
        "terminal": terminal,
        "denied": denied,
        "actions": actions,
        "answer": messages[-1] if messages else "",
        "models": sorted(models),
    }
