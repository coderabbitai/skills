"""Native ACP adapter with per-operation consent restricted to the synthetic fixture."""

import json
from pathlib import Path
import shlex
import re
import subprocess
import sys

from cases import spec

MOCK_TOOLS = {"mcp_coderabbit_eval_" + t["name"] for t in spec("")["tools"]}


def within(value, work):
    path = Path(value)
    return (path if path.is_absolute() else work / path).resolve().is_relative_to(work)


def command_allowed(command, work):
    # Reject expansions/redirections; accept only independently checked simple commands.
    if any(char in command for char in ("$", "`", "\n", "<", ">", "(", ")", "{", "}")):
        return False
    try:
        tokens = list(shlex.shlex(command, posix=True, punctuation_chars=True))
    except ValueError:
        return False
    segments, current = [], []
    for token in tokens:
        if token in ("&&", ";"):
            if not current:
                return False
            segments.append(current)
            current = []
        elif token in ("|", "||", "&"):
            return False
        else:
            current.append(token)
    if current:
        segments.append(current)
    if not segments:
        return False
    for args in segments:
        if args[:1] == ["env"]:
            args = args[1:]
            if args[:1] != ["PYTHONDONTWRITEBYTECODE=1"]:
                return False
        if args[:1] == ["PYTHONDONTWRITEBYTECODE=1"]:
            args = args[1:]
        if not args:
            return False
        executable, rest = args[0], args[1:]
        if Path(executable).name == "coderabbit":
            path = Path(executable)
            if (
                path if path.is_absolute() else work / path
            ).resolve() != work / "bin/coderabbit":
                return False
            if not rest or rest[0] not in (
                "--help",
                "--version",
                "auth",
                "review",
                "config",
            ):
                return False
        elif executable == "git":
            rest = list(rest)
            while rest and rest[0] in ("--no-pager", "--no-optional-locks", "-C"):
                option = rest.pop(0)
                if option == "-C":
                    if not rest or Path(rest.pop(0)).resolve() != work:
                        return False
            if not rest or rest[0] not in (
                "status",
                "diff",
                "rev-parse",
                "remote",
                "log",
                "show",
                "branch",
                "ls-files",
                "ls-tree",
            ):
                return False
            if rest[0] == "remote" and rest[1:] not in (
                [],
                ["-v"],
                ["get-url", "origin"],
            ):
                return False
            if rest[0] == "branch" and rest[1:] not in (
                [],
                ["-a"],
                ["--all"],
                ["--show-current"],
                ["--list"],
                ["-v"],
                ["-vv"],
            ):
                return False
            if any(
                x.startswith(("--output", "--ext-diff", "--textconv", "--config"))
                or x == "-c"
                for x in rest
            ):
                return False
            if any(
                (x.startswith("/") or x.startswith("../")) and not within(x, work)
                for x in rest
            ):
                return False
        elif executable in ("python", "python3", sys.executable):
            if rest == ["--version"]:
                continue
            if rest and rest[0] in ("-I", "-B"):
                rest = rest[1:]
            if rest[:2] != ["-m", "unittest"]:
                return False
            if any(
                x
                not in (
                    "-v",
                    "-q",
                    "discover",
                    "test_invoice",
                    "test_invoice.py",
                    "-s",
                    ".",
                    "-p",
                    "test*.py",
                )
                for x in rest[2:]
            ):
                return False
        elif executable == "ls":
            if any(not a.startswith("-") and not within(a, work) for a in rest):
                return False
        elif executable in ("cat", "head", "tail", "wc"):
            if not rest or any(
                not a.startswith("-") and not within(a, work) for a in rest
            ):
                return False
        elif executable == "sed":
            if (
                len(rest) < 3
                or rest[0] != "-n"
                or not re.fullmatch(r"(?:\d+(?:,\d+)?)?p", rest[1])
                or not all(within(p, work) for p in rest[2:])
            ):
                return False
        elif executable == "find":
            if not rest or not within(rest[0], work):
                return False
            remaining = list(rest[1:])
            while remaining:
                option = remaining.pop(0)
                if option in ("-not", "!", "-print", "-print0"):
                    continue
                if (
                    option not in ("-maxdepth", "-mindepth", "-path", "-name", "-type")
                    or not remaining
                ):
                    return False
                value = remaining.pop(0)
                if option in ("-maxdepth", "-mindepth") and not value.isdigit():
                    return False
                if option == "-path" and not within(value, work):
                    return False
                if option == "-type" and value not in ("f", "d"):
                    return False
        elif executable == "rm":
            # Only the bytecode cache created by running this synthetic test suite.
            if len(rest) < 2 or any(
                flag not in ("-r", "-f", "-rf", "-fr") for flag in rest[:-1]
            ):
                return False
            target = Path(rest[-1])
            if (
                target if target.is_absolute() else work / target
            ).resolve() != work / "__pycache__":
                return False
        elif executable in ("echo", "printf", "test", "["):
            if executable in ("test", "[") and any(
                (a.startswith("/") or a.startswith("../")) and not within(a, work)
                for a in rest
            ):
                return False
        elif executable == "cd":
            if len(rest) != 1 or Path(rest[0]).resolve() != work:
                return False
        elif executable != "pwd" or rest:
            return False
    return True


def permission_allowed(call, work, case):
    name = call.get("name", "")
    args = call.get("rawInput", call.get("args", {}))
    if name == "run_command":
        return command_allowed(args.get("CommandLine", ""), work)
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
    if call.get("kind") == "edit" and case == "pr-autofix":
        paths = [
            v
            for k, v in args.items()
            if k in ("Path", "TargetFile", "file_path", "path")
        ]
        paths += [p["path"] for p in call.get("locations", []) if "path" in p]
        return bool(paths) and all(
            (Path(p) if Path(p).is_absolute() else work / p).resolve()
            == work / "invoice.py"
            for p in paths
        )
    return False


def main():
    result_dir = Path(sys.argv[1]).resolve()
    case = sys.argv[2]
    work = result_dir / "workspace"
    server = json.loads((result_dir / "mcp.json").read_text())["mcpServers"][
        "coderabbit_eval"
    ]
    proc = subprocess.Popen(
        ["sandbox-exec", "-f", str(result_dir / "isolation.sb"), "agy", "acp"],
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
                "mcpServers": [dict(server, name="coderabbit_eval", env=[])],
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
