"""Parent-owned local MCP backend, outside every native host's process/sandbox."""

from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import secrets
import threading

from fixture_tools import execute, NAMES
from mock_server import answer, validate


def dispatch(request, work, case, spec, log):
    """Preserve JSON-RPC IDs, including optional capability-discovery failures."""
    request_id = request.get("id") if isinstance(request, dict) else None
    try:
        method = request.get("method")
        if method == "initialize":
            result = {
                "protocolVersion": request["params"]["protocolVersion"],
                "capabilities": {"tools": {}},
                "serverInfo": {
                    "name": "coderabbit-execution-fixture",
                    "version": "2.0.0",
                },
            }
        elif method == "tools/list":
            result = {"tools": spec["tools"]}
        elif method == "tools/call":
            params = request.get("params")
            if not isinstance(params, dict) or not isinstance(params.get("name"), str):
                name, args = "invalid_tool_call", params
                response, failed = {"error": "Invalid tool parameters"}, True
            else:
                name, args = params["name"], params.get("arguments", {})
                error = validate(spec, name, args)
                if error:
                    response, failed = error, True
                elif name in NAMES:
                    response, failed = execute(work, case, name, args)
                else:
                    response, failed = answer(spec, name, args)
            with log.open("a") as output:
                output.write(
                    json.dumps(
                        {
                            "name": name,
                            "arguments": args,
                            "response": response,
                            "isError": failed,
                        }
                    )
                    + "\n"
                )
            if name == "invalid_tool_call":
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {"code": -32602, "message": "Invalid tool parameters"},
                }
            result = {
                "content": [{"type": "text", "text": json.dumps(response)}],
                "isError": failed,
            }
        elif method == "ping":
            result = {}
        else:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32601, "message": "Method not found"},
            }
        return {"jsonrpc": "2.0", "id": request_id, "result": result}
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32602, "message": str(exc)},
        }


@contextmanager
def serve(work, case, spec, log):
    token = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(40)

        def log_message(self, *args):
            pass

        def do_POST(self):
            if (
                self.path != "/rpc"
                or self.headers.get("Authorization") != "Bearer " + token
            ):
                self.send_error(403)
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 262144:
                    raise ValueError("Request size exceeds fixture limits")
                request = json.loads(self.rfile.read(length))
            except (ValueError, TimeoutError):
                self.send_error(400)
                return
            output = dispatch(request, work, case, spec, log)
            payload = json.dumps(output).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield {"url": f"http://127.0.0.1:{server.server_port}/rpc", "token": token}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
