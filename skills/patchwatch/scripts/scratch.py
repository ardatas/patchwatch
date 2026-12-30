"""Allocate and retire disposable package caches for one Patchwatch worker."""

import argparse
import os
import re
import secrets
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path

TOOLS = {"npm", "pnpm", "uv", "pip", "playwright", "turbo"}
MARKER = ".patchwatch-scratch"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(root):
    info = root.lstat()
    return f"{root.name} {info.st_dev} {info.st_ino}\n"


def create():
    root = Path(tempfile.gettempdir()).resolve() / ("patchwatch-" + secrets.token_hex(16))
    root.mkdir(mode=0o700)
    with (root / MARKER).open("x", encoding="ascii") as marker:
        marker.write(identity(root))
    return root


def validate(root):
    require(root.parent == Path(tempfile.gettempdir()).resolve(), "Unexpected parent")
    require(re.fullmatch(r"patchwatch-[a-f0-9]{32}", root.name), "Invalid run name")
    info = root.lstat()
    require(stat.S_ISDIR(info.st_mode) and not root.is_mount(), "Invalid run directory")
    require(info.st_uid == os.getuid() and not info.st_mode & 0o077, "Unsafe permissions")
    marker = root / MARKER
    require(stat.S_ISREG(marker.lstat().st_mode), "Invalid marker")
    with marker.open("rb") as stream:
        require(stream.read(256) == identity(root).encode("ascii"), "Marker mismatch")


def uv_marker(path, here):
    # uv creates an empty Git discovery boundary in the source distribution cache.
    if path.name != "uv" or here.parent != path or not re.fullmatch(r"sdists-v[0-9]+", here.name):
        return False
    marker = (here / ".git").lstat()
    return stat.S_ISREG(marker.st_mode) and not marker.st_size and (path / "CACHEDIR.TAG").is_file()


def plan(root):
    validate(root)
    paths = sorted(p for p in root.iterdir() if p.name != MARKER)
    for path in paths:
        require(path.name in TOOLS and stat.S_ISDIR(path.lstat().st_mode),
                f"Unexpected entry {path.name!r}")
        for folder, dirs, files in os.walk(path, onerror=raise_error):
            here = Path(folder)
            require(not here.is_mount(), "Mounted directory")
            entries = set(dirs + files)
            if ".git" in entries:
                require(uv_marker(path, here), "Checkout in scratch")
            protected = {"PG_VERSION", "reports", "evidence", "snapshots", "memory.md", "automation.toml"}
            require(not protected.intersection(entries), "Database or saved state in scratch")
    return paths


def raise_error(error):
    raise error


def check_idle(root):
    result = subprocess.run(
        ["lsof", "-nP", "-u", str(os.getuid()), "-Fn"],
        capture_output=True, timeout=60, check=True,
    )
    names = result.stdout.splitlines()
    require(any(n.startswith(b"n/") for n in names), "Cannot verify open files")
    prefix = b"n" + os.fsencode(root)
    require(not any(n == prefix or n.startswith(prefix + b"/") for n in names),
            "Scratch directory is in use")


def clean(root):
    require(shutil.rmtree.avoids_symlink_attacks, "Safe directory removal unavailable")
    paths = plan(root)
    check_idle(root)
    validate(root)
    for path in paths:
        shutil.rmtree(path)
    require(list(root.iterdir()) == [root / MARKER], "Scratch directory changed")
    (root / MARKER).unlink()
    root.rmdir()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("new")
    for action in ("preview", "clean"):
        commands.add_parser(action).add_argument("root", type=Path)
    args = parser.parse_args()
    if os.name != "posix":
        parser.error("Use a private disposable workspace on this platform")
    if args.action == "new":
        print(create())
        return
    if args.action == "preview":
        for path in plan(args.root):
            print(path)
    else:
        clean(args.root)
        print("Removed worker scratch directory")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Scratch operation incomplete: {exc}") from exc
