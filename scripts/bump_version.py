"""Bump a project's version in pyproject.toml and/or package.json.

Semver only: --part major|minor|patch, or --to X.Y.Z for an explicit
version. Prints old -> new for each file changed.

Exit codes: 0 = bumped, 1 = usage error / no version found / bad version.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
PYPROJECT_RE = re.compile(r'^(version\s*=\s*")[^"]+(")', re.MULTILINE)


def parse(version: str) -> tuple[int, int, int]:
    match = VERSION_RE.match(version.strip())
    if not match:
        raise ValueError(f"not a semver X.Y.Z version: {version!r}")
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def bump(version: str, part: str) -> str:
    major, minor, patch = parse(version)
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def bump_pyproject(path: pathlib.Path, new: str) -> str:
    text = path.read_text()
    match = PYPROJECT_RE.search(text)
    if not match:
        raise ValueError(f"no version = \"...\" found in {path}")
    old = match.group(0)
    path.write_text(PYPROJECT_RE.sub(lambda m: m.group(1) + new + m.group(2), text, count=1))
    return old


def bump_package_json(path: pathlib.Path, new: str) -> str:
    data = json.loads(path.read_text())
    if "version" not in data:
        raise ValueError(f"no \"version\" key in {path}")
    old = data["version"]
    parse(old)  # validate semver before writing
    data["version"] = new
    path.write_text(json.dumps(data, indent=2) + "\n")
    return old


def read_current(project: pathlib.Path) -> str:
    """Current version from pyproject.toml, else package.json."""
    pyproject = project / "pyproject.toml"
    if pyproject.is_file():
        match = PYPROJECT_RE.search(pyproject.read_text())
        if match:
            return re.search(r'"([^"]+)"', match.group(0)).group(1)
    package = project / "package.json"
    if package.is_file():
        data = json.loads(package.read_text())
        if "version" in data:
            return data["version"]
    raise ValueError("no version found in pyproject.toml or package.json")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bump-version",
        description="Bump a project's semver version.",
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--part", choices=["major", "minor", "patch"])
    group.add_argument("--to", help="explicit version, e.g. 1.2.3")
    parser.add_argument("path", nargs="?", default=".", help="project directory")
    args = parser.parse_args(argv)

    project = pathlib.Path(args.path)
    if not project.is_dir():
        print(f"bump-version: not a directory: {args.path}", file=sys.stderr)
        return 1
    try:
        current = read_current(project)
        if args.to is not None:
            new = ".".join(str(n) for n in parse(args.to))
        else:
            new = bump(current, args.part)
    except ValueError as exc:
        print(f"bump-version: {exc}", file=sys.stderr)
        return 1

    changed = 0
    for filename, bumper in (("pyproject.toml", bump_pyproject), ("package.json", bump_package_json)):
        target = project / filename
        if not target.is_file():
            continue
        try:
            old = bumper(target, new)
        except ValueError as exc:
            print(f"bump-version: {exc}", file=sys.stderr)
            return 1
        print(f"{filename}: {old} -> {new}")
        changed += 1
    if not changed:
        print("bump-version: no pyproject.toml or package.json found", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
