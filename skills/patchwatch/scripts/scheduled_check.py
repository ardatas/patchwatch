"""Run one private, nonoverlapping package-only Patchwatch scan on POSIX."""

import argparse
import json
import os
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import fcntl
except ImportError:
    fcntl = None

SCRIPT = Path(__file__).resolve().with_name("patchwatch.py")


def private_state(project, state):
    if not project.is_absolute() or not state.is_absolute():
        raise ValueError("project and state must be absolute paths")
    if state.is_symlink():
        raise ValueError("state must not be a symbolic link")
    project, state = project.resolve(), state.resolve()
    if not project.is_dir():
        raise ValueError("expected an existing project directory")
    if state.is_relative_to(project) or project.is_relative_to(state):
        raise ValueError("state must be a separate directory outside the checkout")
    metadata = state.stat()
    if not stat.S_ISDIR(metadata.st_mode):
        raise ValueError("expected an existing private state directory")
    if metadata.st_uid != os.getuid() or metadata.st_mode & 0o077:
        raise ValueError("state must be owned by this user with no group/other access")
    return project, state


def private_file(path, required=True):
    if path.is_symlink():
        raise ValueError(f"{path.name} must not be a symbolic link")
    if not path.exists():
        if required:
            raise ValueError(f"missing {path.name}")
        return False
    metadata = path.stat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.getuid():
        raise ValueError(f"{path.name} must be a regular file owned by this user")
    # The state directory itself prevents access by other users, but mode 0600
    # also protects individual reports if they are moved out of that directory.
    if metadata.st_mode & 0o077:
        raise ValueError(f"{path.name} must have no group/other access")
    return True


def valid_report(path, result=None):
    private_file(path)
    report = json.loads(path.read_text(encoding="utf-8"))
    fields = ("components", "files", "review", "findings", "errors")
    if not isinstance(report, dict) or not all(
        isinstance(report.get(key), list) for key in fields
    ):
        raise ValueError("expected a full Patchwatch JSON report")
    if report["errors"] or any(
        not isinstance(gap, str) or "unreadable" in gap for gap in report["review"]
    ):
        raise ValueError("incomplete report")
    if report.get("osv") != "requested" or type(report.get("queries")) is not int:
        raise ValueError("expected an OSV package review")
    if report["queries"] <= 0:
        raise ValueError("no eligible package queries; check the reviewed allowlist")
    if type(report.get("matches")) is not int or report["matches"] != len(report["findings"]):
        raise ValueError("invalid advisory match count")
    if result is not None and result != int(report["matches"] > 0):
        raise ValueError("scan status does not match advisory count")


def publish_baseline(source, destination):
    # The scanner wrote a complete private snapshot to a fresh path. Preserve
    # that report under its run directory and atomically replace only last.json.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, delete=False) as out:
            temporary = Path(out.name)
            out.write(source.read_bytes())
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def run(project, state):
    if fcntl is None:
        raise ValueError("the scheduler helper requires POSIX file locking")
    project, state = private_state(project, state)
    allowlist, baseline = state / "public-packages", state / "last.json"
    private_file(allowlist)
    # Keep one persistent lock inode; do not unlink it after release or it
    # becomes possible for otherwise-correct overlapping invocations to race.
    lock_path = state / "run.lock"
    private_file(lock_path, required=False)
    descriptor = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "rb") as lock:
        if not stat.S_ISREG(os.fstat(lock.fileno()).st_mode):
            raise ValueError("run.lock must be a regular file")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("another scan is running; last.json was not changed") from None
        has_baseline = private_file(baseline, required=False)
        if has_baseline:
            valid_report(baseline)
        directory = Path(tempfile.mkdtemp(prefix="scan-", dir=state))
        snapshot = directory / "report.json"
        args = [
            sys.executable, "-I", "-B", str(SCRIPT), str(project), "--osv",
            "--allowlist", str(allowlist), "--fail-on-findings", "--save", str(snapshot),
        ]
        if has_baseline:
            args.extend(["--previous", str(baseline)])
        result = subprocess.run(args, cwd=state, check=False).returncode
        if result not in (0, 1):
            raise ValueError("scan failed or is incomplete; last.json was not changed")
        valid_report(snapshot, result)
        publish_baseline(snapshot, baseline)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, type=Path, help="absolute checkout path")
    parser.add_argument("--state", required=True, type=Path, help="existing private state directory")
    args = parser.parse_args()
    os.umask(0o077)
    try:
        return run(args.project, args.state)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Patchwatch scheduler: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
