"""Read version evidence without invoking the target project's tools."""

import json
import os
import re
import shlex
import tomllib
from pathlib import Path

try:
    import yaml
except ImportError:
    yaml = None

SKIP = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".next",
    ".nuxt",
    ".terraform",
    ".yarn",
    "vendor",
    "target",
    "dist",
    ".cache",
}
RUNTIMES = {
    ".nvmrc": "node",
    ".node-version": "node",
    ".python-version": "python",
    ".ruby-version": "ruby",
    ".java-version": "java",
    ".go-version": "go",
    ".terraform-version": "terraform",
    ".bun-version": "bun",
}
REVIEW = {
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "libs.versions.toml",
    "Gemfile",
    "Pipfile",
    "bun.lockb",
    "bun.lock",
    "deno.lock",
    "deno.json",
    "mix.lock",
    "pubspec.lock",
    "Package.resolved",
    "Podfile.lock",
    "flake.lock",
    "Chart.yaml",
    "Chart.lock",
    "renovate.json",
    "Makefile",
    "Jenkinsfile",
    "composer.json",
    "Cargo.toml",
    "requirements.in",
    "devcontainer.json",
    "go.work",
    "setup.py",
    "setup.cfg",
    "environment.yml",
    "global.json",
    "gradle-wrapper.properties",
    "Dockerfile.in",
    "Directory.Packages.props",
}
JSON = {
    "package.json",
    "package-lock.json",
    "npm-shrinkwrap.json",
    "Pipfile.lock",
    "composer.lock",
    "packages.lock.json",
}
TOML = {
    "pyproject.toml",
    "Cargo.lock",
    "poetry.lock",
    "uv.lock",
    "rust-toolchain.toml",
    "mise.toml",
    ".mise.toml",
    "pylock.toml",
}
LIMIT = 25 * 1024 * 1024


def clean(value):
    if not isinstance(value, (str, int, float)):
        return "unknown"
    s = str(value).strip()
    if "://" in s or re.search(r"(?i)(token|password|secret|signature)=", s):
        return "[external reference]"
    return "".join(c for c in s if c.isprintable())[:240] or "unknown"


def yaml_components(doc, filename, add):
    if not isinstance(doc, dict):
        return
    if filename == "pnpm-lock.yaml":
        for key in doc.get("packages", {}):
            # Modern pnpm package keys, including scopes and peer suffixes.
            name, sep, version = key.split("(")[0].lstrip("/").rpartition("@")
            if not sep or not name or not version:
                raise ValueError("unrecognized pnpm key")
            add("npm", name, version, "locked")
        return
    if filename.startswith("cloudbuild"):
        for step in doc.get("steps", []):
            if isinstance(step, dict) and isinstance(step.get("name"), str):
                image(step["name"], add)
    for job in (doc.get("jobs") or {}).values():
        if isinstance(job, dict):
            runner = job.get("runs-on")
            if runner:
                for label in runner if isinstance(runner, list) else [runner]:
                    add("runner", "GitHub Actions", label)
            for step in [job, *(job.get("steps") or [])]:
                if not isinstance(step, dict):
                    continue
                uses = step.get("uses", "")
                if "@" in uses:
                    add("action", *uses.rsplit("@", 1))
                for key, value in (step.get("with") or {}).items():
                    if key.endswith("-version"):
                        add("tool", key[:-8], value)
    pending = [doc]
    seen = set()
    while pending:
        node = pending.pop()
        if not isinstance(node, (dict, list)) or id(node) in seen:
            continue
        seen.add(id(node))
        if isinstance(node, dict):
            for key, value in node.items():
                if key in {"image", "container"} and isinstance(value, str):
                    image(value, add)
                pending.append(value)
        else:
            pending.extend(node)


def image(ref, add):
    name, sep, digest = ref.partition("@")
    tag = ""
    if ":" in name.split("/")[-1]:
        name, tag = name.rsplit(":", 1)
    if name.lower() != "scratch":
        add("image", name, tag + sep + digest if tag or digest else "latest (implicit)")


def system_packages(text, add, gap):
    """Recognize literal package operands only. Never invoke a shell."""
    for line in text.replace("\\\n", " ").splitlines():
        if not re.match(r"^\s*RUN\s+", line, re.I):
            continue
        for command in re.split(r"&&|;|\|\|", line):
            match = re.match(
                r"\s*(?:RUN\s+)?(?:apt(?:-get)?\s+install|apk\s+add|(?:yum|dnf)\s+install)\s+(.*)",
                command,
                re.I,
            )
            if not match:
                continue
            for operand in shlex.split(match[1], comments=True):
                if operand.startswith("-"):
                    continue
                name, _, version = operand.partition("=")
                if re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9.+_:-]*", name):
                    add("os-package", name, version or "unknown")
                else:
                    gap("verify dynamic OS package operands")


def parse(filename, text, add, gap):
    if filename in JSON:
        data = json.loads(text)
        if filename == "package.json":
            for section in (
                "dependencies",
                "devDependencies",
                "optionalDependencies",
                "peerDependencies",
            ):
                for name, spec in data.get(section, {}).items():
                    add("npm", name, spec, "declared", section)
            for name, spec in data.get("engines", {}).items():
                add("tool", name, spec)
            manager = data.get("packageManager", "")
            if "@" in manager:
                add("tool", *manager.rsplit("@", 1))
        elif filename in {"package-lock.json", "npm-shrinkwrap.json"}:
            if "packages" in data:
                # Evidence lines identify the path entry, including nested installations.
                entries = {}
                for line_no, line in enumerate(text.splitlines(), 1):
                    match = re.match(r'^\s*"([^"]*node_modules/[^"]+)"\s*:\s*\{', line)
                    if match:
                        entries[match[1]] = line_no
                for path, pkg in data["packages"].items():
                    if "node_modules/" in path and not pkg.get("link"):
                        add(
                            "npm",
                            pkg.get("name") or path.rsplit("node_modules/", 1)[1],
                            pkg.get("version"),
                            "locked",
                            line=entries.get(path),
                        )
                        if pkg.get("deprecated"):
                            gap(
                                f"check support for deprecated npm package {clean(path.rsplit('node_modules/', 1)[-1])}"
                            )
            else:
                pending = [data]
                while pending:
                    for name, pkg in pending.pop().get("dependencies", {}).items():
                        add("npm", name, pkg.get("version"), "locked")
                        pending.append(pkg)
        elif filename == "composer.lock":
            for section in ("packages", "packages-dev"):
                for pkg in data.get(section, []):
                    add("Packagist", pkg["name"], pkg["version"], "locked", section)
        elif filename == "Pipfile.lock":
            for group in ("default", "develop"):
                for name, pkg in data.get(group, {}).items():
                    add("PyPI", name, pkg.get("version", "").removeprefix("=="), "locked")
        else:
            for group in data["dependencies"].values():
                for name, pkg in group.items():
                    add("NuGet", name, pkg.get("resolved"), "locked")
    elif filename in TOML:
        data = tomllib.loads(text)
        if filename == "pyproject.toml":
            project = data.get("project", {})
            if "requires-python" in project:
                add("tool", "python", project["requires-python"])
            groups = [
                project.get("dependencies", []),
                data.get("build-system", {}).get("requires", []),
                *project.get("optional-dependencies", {}).values(),
                *data.get("dependency-groups", {}).values(),
            ]
            for group in groups:
                for item in group:
                    if isinstance(item, str):
                        requirement(item, add, gap)
            poetry = data.get("tool", {}).get("poetry", {})
            for name, spec in poetry.get("dependencies", {}).items():
                add(
                    "PyPI" if name != "python" else "tool",
                    name,
                    spec.get("version") if isinstance(spec, dict) else spec,
                )
            if "tool" in data:
                gap("review build tools, plugins and nonstandard dependency groups")
        elif filename == "rust-toolchain.toml":
            add("tool", "rust", data["toolchain"]["channel"])
        elif filename.endswith("mise.toml"):
            for name, version in data.get("tools", {}).items():
                add("tool", name, version if isinstance(version, str) else "review config")
        else:
            for pkg in data.get("package", data.get("packages", [])):
                if filename == "uv.lock" and "registry" not in pkg.get("source", {}):
                    gap("review workspace, path or VCS packages")
                    continue
                add(
                    "crates.io" if filename == "Cargo.lock" else "PyPI",
                    pkg["name"],
                    pkg.get("version"),
                    "locked",
                )
    elif filename in RUNTIMES:
        add("tool", RUNTIMES[filename], text.splitlines()[0])
    elif filename == ".tool-versions":
        for line in text.splitlines():
            parts = line.partition("#")[0].split()
            if len(parts) >= 2:
                add("tool", parts[0], " ".join(parts[1:]))
    elif filename.endswith((".yaml", ".yml")):
        if not yaml:
            gap("YAML requires PyYAML or manual inspection")
            return
        try:
            for doc in yaml.safe_load_all(text):
                yaml_components(doc, filename, add)
        except yaml.YAMLError:
            gap("unreadable YAML")
    elif filename == "go.mod":
        for line in text.splitlines():
            parts = line.partition("//")[0].split()
            if not parts:
                continue
            if parts[0] in ("go", "toolchain"):
                add("tool", "go", parts[1])
            elif parts[0] in ("replace", "exclude") or "=>" in parts:
                gap("resolve Go replacements and exclusions")
            elif m := re.match(r"^\s*(?:require\s+)?(\S+)\s+(v\d+\S*)", line):
                add("Go", *m.groups(), "selected")
        gap("verify effective Go module graph and build tags")
    elif filename == "Gemfile.lock":
        for name, version in re.findall(r"^    ([\w.-]+) \(([^)]+)\)", text, re.M):
            add("RubyGems", name, version, "locked")
    elif filename == "yarn.lock":
        for block in re.split(r"\n(?=\S)", text):
            match = re.match(r'["\']?(@?[^@\s]+)@', block)
            version = re.search(r'^\s+version:?\s+["\']?([\w.+-]+)', block, re.M)
            if match and version:
                add("npm", match[1], version[1], "locked")
        gap("verify Yarn aliases, patches and workspaces")
    elif filename.startswith("requirements") or filename.endswith(".txt"):
        for line in text.splitlines():
            if line.strip() and not line.lstrip().startswith("#"):
                requirement(line, add, gap)
    elif filename == "gradle.lockfile":
        for group, artifact, version in re.findall(r"^([^:\s]+):([^:\s]+):([^=\s]+)=", text, re.M):
            add("Maven", group + ":" + artifact, version, "locked")
    elif filename == ".terraform.lock.hcl":
        for name, version in re.findall(
            r'provider\s+"([^"]+)"\s*\{\s*version\s*=\s*"([^"]+)"', text
        ):
            add("provider", name, version, "locked")
    else:
        system_packages(text, add, gap)
        stages = set()
        for ref, stage in re.findall(
            r"^\s*FROM\s+(?:--\S+\s+)*(\S+)(?:\s+AS\s+(\S+))?", text, re.I | re.M
        ):
            if ref.lower() not in stages:
                image(ref, add)
            if stage:
                stages.add(stage.lower())
        gap("review build arguments, OS packages and downloaded binaries")


def requirement(line, add, gap):
    m = re.match(r"^\s*([\w.-]+)(?:\[[^]]+\])?\s*([^;#\\]*)", line)
    if not m or line.strip().startswith("-") or "://" in line:
        gap("review Python includes, local paths and alternate sources")
        return
    name, spec = m.groups()
    spec = spec.strip()
    if ";" in line:
        gap("verify Python environment markers")
    if spec.startswith("==") and "*" not in spec:
        add("PyPI", name, spec[2:].strip(), "pinned")
    else:
        add("PyPI", name, spec)


def scan(root):
    components, gaps, files = {}, set(), []

    def onerror(exc):
        gaps.add(f"unreadable directory ({type(exc).__name__})")

    for folder, dirs, names in os.walk(root, onerror=onerror):
        dirs[:] = [d for d in dirs if d not in SKIP and not (Path(folder) / d).is_symlink()]
        for name in names:
            path = Path(folder) / name
            rel = path.relative_to(root).as_posix()

            def gap(reason, rel=rel):
                gaps.add(f"{rel}: {reason}")

            def add(kind, package, version, evidence="declared", group="", rel=rel, line=None):
                key = (kind, clean(package), clean(version), evidence, rel, group)
                lines = components.setdefault(key, set())
                if line:
                    lines.add(line)
                if (kind == "image" and str(package).split("/")[-1] == "node") or (
                    kind == "tool" and package == "node"
                ):
                    gap("verify bundled npm and the resolved Node.js version")

            if name in REVIEW or name.endswith((".csproj", ".fsproj", ".tf", ".bicep", ".gemspec")):
                gap("inspect manually")
                continue
            if not (
                name in JSON | TOML | RUNTIMES.keys()
                or name
                in {
                    ".tool-versions",
                    "go.mod",
                    "Gemfile.lock",
                    "yarn.lock",
                    "gradle.lockfile",
                    ".terraform.lock.hcl",
                }
                or name.endswith((".yaml", ".yml", ".dockerfile"))
                or name.startswith(("Dockerfile", "Containerfile"))
                or (
                    name.endswith(".txt")
                    and (
                        name.startswith("requirements")
                        or "requirements" in path.relative_to(root).parts
                    )
                )
            ):
                continue
            if path.is_symlink() or not path.is_file():
                gap("skipped symlink or special file")
                continue
            try:
                if path.stat().st_size > LIMIT:
                    gap("over 25 MiB")
                    continue
                files.append(rel)
                parse(name, path.read_text(encoding="utf-8-sig"), add, gap)
            except (
                OSError,
                ValueError,
                TypeError,
                KeyError,
                AttributeError,
                IndexError,
                RecursionError,
            ) as exc:
                gap(f"partial or unreadable ({type(exc).__name__})")
    keys = ("ecosystem", "name", "version", "evidence", "source", "group")
    return {
        "components": [
            {**dict(zip(keys, row, strict=True)), "lines": sorted(components[row])}
            for row in sorted(components)
        ],
        "review": sorted(gaps),
        "files": sorted(files),
    }
