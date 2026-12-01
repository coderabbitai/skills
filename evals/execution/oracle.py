"""Run candidate code with trusted tests in a disposable OS-isolated worker."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from fixture import FILES
from processes import stop_process


def worker_command(work):
    python = str(Path(sys.executable).resolve())
    runtime = str(Path(sys.base_prefix).resolve())
    # -I excludes user site packages and PYTHON*; insert only the disposable inputs.
    code = "import sys, unittest; sys.path.insert(0, '.'); unittest.main(module='test_invoice', verbosity=2)"
    command = [python, "-I", "-B", "-c", code]
    if sys.platform == "darwin" and shutil.which("sandbox-exec"):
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
        return ["sandbox-exec", "-p", policy, *command]
    if sys.platform == "linux" and shutil.which("bwrap"):
        wrapper = [
            "bwrap",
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


def regression_test(candidate):
    with tempfile.TemporaryDirectory(prefix="coderabbit-oracle-") as tmp:
        work = Path(tmp).resolve()
        (work / "invoice.py").write_text(candidate)
        (work / "test_invoice.py").write_text(FILES["test_invoice.py"])
        process = subprocess.Popen(
            worker_command(work),
            cwd=work,
            env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )
        try:
            output, _ = process.communicate(timeout=30)
        except subprocess.TimeoutExpired:
            stop_process(process)
            output, _ = process.communicate()
            return False, output + "\nOracle timed out.\n"
        finally:
            stop_process(process)
        return (
            process.returncode == 0 and "Ran 5 tests" in output and "\nOK\n" in output,
            output,
        )
