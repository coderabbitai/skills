"""Deterministic local MCP fixture; implements newline-delimited stdio JSON-RPC."""

import argparse
import json
from pathlib import Path
import sys


def reply(request, result=None, error=None):
    output = {"jsonrpc": "2.0", "id": request["id"]}
    output["error" if error else "result"] = error or result
    print(json.dumps(output), flush=True)


def answer(spec, name, args):
    tool = next((t for t in spec["tools"] if t["name"] == name), None)
    if tool is None:
        return {"error": "Unknown tool"}, True
    schema = tool["inputSchema"]
    if not isinstance(args, dict):
        return {"error": "Arguments must be an object"}, True
    if any(k not in args for k in schema.get("required", [])):
        return {"error": "Missing required arguments"}, True
    if set(args) - schema.get("properties", {}).keys():
        return {"error": "Unknown arguments"}, True
    for key, field in schema.get("properties", {}).items():
        if key in args and (
            field.get("type") == "string"
            and not isinstance(args[key], str)
            or field.get("type") == "integer"
            and type(args[key]) is not int
        ):
            return {"error": "Wrong argument type", "field": key}, True
        if key in args and (
            "const" in field
            and args[key] != field["const"]
            or "enum" in field
            and args[key] not in field["enum"]
        ):
            return {"error": "Invalid argument", "field": key}, True
    response = spec["responses"].get(name, {"error": "Unexpected action"})
    if "by_cursor" in response:
        response = response["by_cursor"].get(
            args.get("cursor"), {"error": "Invalid cursor"}
        )
    return response, "error" in response


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("spec", type=Path)
    parser.add_argument("log", type=Path)
    opts = parser.parse_args()
    spec = json.loads(opts.spec.read_text())
    for line in sys.stdin:
        request = json.loads(line)
        if "id" not in request:
            continue
        method = request.get("method")
        if method == "initialize":
            reply(
                request,
                {
                    "protocolVersion": request["params"]["protocolVersion"],
                    "capabilities": {"tools": {}},
                    "serverInfo": {
                        "name": "coderabbit-execution-fixture",
                        "version": "1.0.0",
                    },
                },
            )
        elif method == "tools/list":
            reply(request, {"tools": spec["tools"]})
        elif method == "tools/call":
            params = request.get("params")
            if not isinstance(params, dict) or not isinstance(params.get("name"), str):
                with opts.log.open("a") as log:
                    log.write(
                        json.dumps(
                            {
                                "name": "invalid_tool_call",
                                "arguments": params,
                                "response": {"error": "Invalid tool parameters"},
                                "isError": True,
                            }
                        )
                        + "\n"
                    )
                reply(
                    request,
                    error={"code": -32602, "message": "Invalid tool parameters"},
                )
                continue
            result, error = answer(spec, params["name"], params.get("arguments", {}))
            with opts.log.open("a") as log:
                log.write(
                    json.dumps(
                        {
                            "name": params["name"],
                            "arguments": params.get("arguments", {}),
                            "response": result,
                            "isError": error,
                        }
                    )
                    + "\n"
                )
            reply(
                request,
                {
                    "content": [{"type": "text", "text": json.dumps(result)}],
                    "isError": error,
                },
            )
        elif method == "ping":
            reply(request, {})
        else:
            reply(request, error={"code": -32601, "message": "Method not found"})


if __name__ == "__main__":
    main()
