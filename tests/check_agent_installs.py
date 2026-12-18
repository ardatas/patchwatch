"""Install into disposable projects and exercise each agent's actual skill path."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "patchwatch"
TARGETS = {
    "codex": ".agents",
    "claude-code": ".claude",
    "cursor": ".agents",
    "gemini-cli": ".agents",
    "github-copilot": ".agents",
    "opencode": ".agents",
    "windsurf": ".windsurf",
    "cline": ".agents",
}


def check_install(agents, copy=False):
    npx = shutil.which("npx")
    if npx is None:
        raise RuntimeError("The install check requires Node.js and npx")
    with tempfile.TemporaryDirectory(prefix="patchwatch-") as temp:
        project = Path(temp)
        args = [
            npx,
            "-y",
            "skills@1.11.0",
            "add",
            str(ROOT),
            "--skill",
            "patchwatch",
            "--project",
            "--no-config",
            "--no-telemetry",
            "-y",
            "-a",
            *agents,
        ]
        if copy:
            args.append("--copy")
        installation = subprocess.run(
            args,
            cwd=project,
            env={**os.environ, "DISABLE_TELEMETRY": "1"},
            capture_output=True,
            text=True,
            timeout=120,
        )
        if installation.returncode:
            raise RuntimeError(installation.stdout + installation.stderr)
        fixture = project / "package.json"
        fixture.write_text('{"dependencies":{"demo":"1.2.3"}}')
        for agent in agents:
            installed = project / TARGETS[agent] / "skills" / "patchwatch"
            if not installed.resolve().is_relative_to(project.resolve()):
                raise RuntimeError(f"{agent} points outside the isolated project")
            for source in SKILL.rglob("*"):
                if not source.is_file() or "__pycache__" in source.parts:
                    continue
                target = installed / source.relative_to(SKILL)
                if target.read_bytes() != source.read_bytes():
                    raise RuntimeError(f"Different content at {target}")
            output = subprocess.check_output(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(installed / "scripts/patchwatch.py"),
                    str(project),
                ],
                cwd=project,
                text=True,
                timeout=30,
            )
            report = json.loads(output)
            if (
                report["queries"]
                or report["errors"]
                or not any(
                    row["name"] == "demo" and row["version"] == "1.2.3"
                    for row in report["components"]
                )
            ):
                raise RuntimeError(f"Offline inventory failed for {agent}")
        print("PASS", ", ".join(agents), "(copy)" if copy else "(default)")


if __name__ == "__main__":
    for name in TARGETS:
        check_install([name])
    check_install(list(TARGETS))
    check_install(list(TARGETS), copy=True)
