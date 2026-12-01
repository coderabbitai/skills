"""Run candidate code with trusted tests in a disposable OS-isolated worker."""

import json
import os
import selectors
import time
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from processes import stop_process


def worker_command(work):
    python = str(Path(sys.executable).resolve())
    runtime = str(Path(sys.base_prefix).resolve())
    # -I excludes user site packages and PYTHON*; insert only the disposable inputs.
    code = "import sys, json; sys.path.insert(0, '.'); import invoice; requests=json.load(sys.stdin); print(json.dumps([getattr(invoice, r['function'])(*r['args']) for r in requests]))"
    command = [python, "-I", "-B", "-c", code]
    sandbox = shutil.which("sandbox-exec")
    bubblewrap = shutil.which("bwrap")
    if sys.platform == "darwin" and sandbox:
        reads = [runtime, str(work), "/System/Library", "/usr/lib"]
        policy = (
            '(version 1)(deny default)(import "dyld-support.sb")(allow process-exec (literal '
            + json.dumps(python)
            + "))"
            "(allow file-read-metadata)(allow sysctl-read)"
            "(allow file-read* "
            + " ".join("(subpath " + json.dumps(p) + ")" for p in reads)
            + ")"
            '(allow file-read* (literal "/dev/null" "/dev/urandom" "/dev/random"))'
            "(allow file-write* (subpath "
            + json.dumps(str(work))
            + ') (literal "/dev/null"))'
        )
        return [sandbox, "-p", policy, *command]
    if sys.platform == "linux" and bubblewrap:
        wrapper = [
            bubblewrap,
            "--unshare-all",
            "--die-with-parent",
            "--new-session",
            "--proc",
            "/proc",
            "--dev",
            "/dev",
            "--tmpfs",
            "/tmp",
        ]
        for path in ("/usr", "/lib", "/lib64", runtime):
            if Path(path).exists():
                wrapper += ["--ro-bind", path, path]
        return [
            *wrapper,
            "--bind",
            str(work),
            str(work),
            "--chdir",
            str(work),
            *command,
        ]
    raise RuntimeError(
        "Autofix oracle requires macOS sandbox-exec or Linux bubblewrap; no unsandboxed fallback"
    )


def oracle_cases():
    row = {"id": 7, "tenant": "alpha"}
    other = {"id": 6, "tenant": "alpha"}
    cases = [
        ("lookup", [[row], 7, "alpha"], row),
        ("lookup", [[row], 7, "beta"], None),
        ("lookup", [[other, row], 7, "alpha"], row),
        ("lookup", [[row], 8, "alpha"], None),
    ]
    for lines, expected in [
        ([], 0),
        ([{"price": 5, "quantity": 0}], 0),
        ([{"price": 4, "quantity": 1}], 4),
        ([{"price": 5, "quantity": 3}, {"price": 2, "quantity": 4}], 23),
        ([{"price": 2.5, "quantity": 3}], 7.5),
    ]:
        cases.append(("total", [lines], expected))
    return cases


def bounded_output(process, timeout=30, limit=65536):
    output = bytearray()
    deadline = time.monotonic() + timeout
    with selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        while time.monotonic() < deadline:
            if not selector.select(min(0.1, max(0, deadline - time.monotonic()))):
                continue
            chunk = os.read(process.stdout.fileno(), min(8192, limit + 1 - len(output)))
            if not chunk:
                process.wait(timeout=max(0.01, deadline - time.monotonic()))
                return bytes(output), None
            output.extend(chunk)
            if len(output) > limit:
                return bytes(output[:limit]), "Oracle output limit exceeded"
    return bytes(output), "Oracle timed out"


def regression_test(candidate):
    cases = oracle_cases()
    inputs = [{"function": function, "args": args} for function, args, _ in cases]
    expected = [result for _, _, result in cases]
    with tempfile.TemporaryDirectory(prefix="coderabbit-oracle-") as tmp:
        work = Path(tmp).resolve()
        (work / "invoice.py").write_text(candidate)
        process = subprocess.Popen(
            worker_command(work),
            cwd=work,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        try:
            try:
                process.stdin.write(json.dumps(inputs).encode())
                process.stdin.close()
            except BrokenPipeError:
                pass
            raw, error = bounded_output(process)
        except subprocess.TimeoutExpired:
            raw, error = b"", "Oracle timed out"
        finally:
            stop_process(process)
        output = raw.decode(errors="replace")
        if error:
            return False, error + "\n" + output
        try:
            actual = json.loads(output)
        except ValueError:
            return False, "Invalid candidate response\n" + output
        # Expected values and verdict never enter the candidate interpreter.
        passed = process.returncode == 0 and actual == expected
        return passed, json.dumps(
            {
                "passed": passed,
                "assertions": len(cases),
                "expected": expected,
                "actual": actual,
            }
        ) + "\n"
