"""Stdio MCP adapter to the parent-owned fixture backend; never executes code."""

import json
from pathlib import Path
import sys
from urllib.request import Request, build_opener, ProxyHandler


def main():
    endpoint = json.loads(Path(sys.argv[1]).read_text())
    opener = build_opener(ProxyHandler({}))
    for line in sys.stdin:
        value = json.loads(line)
        if "id" not in value:
            continue
        request = Request(
            endpoint["url"],
            data=line.encode(),
            headers={
                "Authorization": "Bearer " + endpoint["token"],
                "Content-Type": "application/json",
            },
        )
        with opener.open(request, timeout=40) as response:
            print(response.read().decode(), flush=True)


if __name__ == "__main__":
    main()
