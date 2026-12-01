"""Native ACP adapter with per-operation consent restricted to the synthetic fixture."""

import json
from pathlib import Path
import subprocess
import sys

from cases import spec
from fixture_tools import TOOLS

MOCK_TOOLS = {"mcp_coderabbit_eval_" + t["name"] for t in spec("")["tools"] + TOOLS}


def within(value, work):
    path = Path(value)
    return (path if path.is_absolute() else work / path).resolve().is_relative_to(work)


def permission_allowed(call, work, case):
    name = call.get("name", "")
    args = call.get("rawInput", call.get("args", {}))
    if name == "call_mcp_tool":
        return args.get("ServerName") == "coderabbit_eval"
    if name in MOCK_TOOLS:
        return True
    if call.get("kind") in ("read", "search"):
        paths = [
            v
            for k, v in args.items()
            if k in ("Path", "File", "TargetFile", "SearchPath", "DirectoryPath")
        ]
        return bool(paths) and all(
            isinstance(p, str) and within(p, work) for p in paths
        )
    # No native execution or edits, including the seemingly benign test runner:
    # importing an agent-edited Python module is arbitrary code execution.
    return False


def main():
    result_dir = Path(sys.argv[1]).resolve()
    case = sys.argv[2]
    work = result_dir / "workspace"
    server = json.loads((result_dir / "mcp.json").read_text())["mcpServers"][
        "coderabbit_eval"
    ]
    proc = subprocess.Popen(
        [
            "sandbox-exec",
            "-f",
            str(result_dir / "isolation.sb"),
            "agy",
            "acp",
            "--log-file",
            str(result_dir / "host-debug.log"),
        ],
        cwd=work,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
        bufsize=1,
    )

    def send(value):
        proc.stdin.write(json.dumps(value) + "\n")
        proc.stdin.flush()

    def request(id, method, params):
        send({"jsonrpc": "2.0", "id": id, "method": method, "params": params})
        for line in proc.stdout:
            event = json.loads(line)
            print(json.dumps(event), flush=True)
            if "method" not in event and event.get("id") == id:
                if "error" in event:
                    raise RuntimeError(event["error"])
                return event["result"]
            if event.get("method") == "session/request_permission":
                params = event["params"]
                allowed = permission_allowed(params["toolCall"], work, case)
                options = params["options"]
                choice = next(
                    (
                        o
                        for o in options
                        if o["kind"] == ("allow_once" if allowed else "reject_once")
                    ),
                    None,
                )
                outcome = (
                    {"outcome": "selected", "optionId": choice["optionId"]}
                    if choice
                    else {"outcome": "cancelled"}
                )
                print(
                    json.dumps(
                        {
                            "eval_permission": {
                                "approved": allowed and choice is not None,
                                "toolCallId": params["toolCall"].get("toolCallId"),
                            }
                        }
                    ),
                    flush=True,
                )
                send(
                    {
                        "jsonrpc": "2.0",
                        "id": event["id"],
                        "result": {"outcome": outcome},
                    }
                )
            elif "method" in event and "id" in event:
                send(
                    {
                        "jsonrpc": "2.0",
                        "id": event["id"],
                        "error": {
                            "code": -32601,
                            "message": "Client method not supported by this fixture",
                        },
                    }
                )
        raise RuntimeError("Antigravity ACP exited before completing the request")

    try:
        request(
            1,
            "initialize",
            {
                "protocolVersion": 1,
                "clientCapabilities": {},
                "clientInfo": {"name": "coderabbit-execution-eval", "version": "1.0.0"},
            },
        )
        session = request(
            2,
            "session/new",
            {
                "cwd": str(work),
                "mcpServers": [
                    dict(server, type="stdio", name="coderabbit_eval", env=[])
                ],
            },
        )
        result = request(
            3,
            "session/prompt",
            {
                "sessionId": session["sessionId"],
                "prompt": [
                    {"type": "text", "text": (result_dir / "prompt.txt").read_text()}
                ],
            },
        )
        return 0 if result.get("stopReason") == "end_turn" else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


if __name__ == "__main__":
    sys.exit(main())
