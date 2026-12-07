"""Build a CHANGELOG.md section from git history since the last tag.

Subjects are grouped by conventional-commit prefix: feat -> Added,
fix -> Fixed, docs -> Documentation, anything else -> Changed. Merge
commits are skipped.

Usage: changelog.py [--since TAG] [--version X.Y.Z] [--out CHANGELOG.md]
Without --out the section is printed. With --out it is prepended to the
file (created with a header if it does not exist).

Exit codes: 0 = written/printed, 1 = not a git repo / git failed.
"""

from __future__ import annotations

import argparse
import datetime
import pathlib
import re
import subprocess
import sys

GROUPS = [
    ("feat", "Added"),
    ("fix", "Fixed"),
    ("docs", "Documentation"),
]
OTHER = "Changed"


def latest_tag(repo: pathlib.Path) -> str | None:
    result = subprocess.run(
        ["git", "-C", str(repo), "describe", "--tags", "--abbrev=0"],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() or None


def subjects(repo: pathlib.Path, since: str | None) -> list[str]:
    range_spec = f"{since}..HEAD" if since else "HEAD"
    result = subprocess.run(
        ["git", "-C", str(repo), "log", range_spec, "--pretty=format:%s"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "git log failed")
    return [
        line.strip()
        for line in result.stdout.splitlines()
        if line.strip() and not line.startswith("Merge ")
    ]


def group(subjects_list: list[str]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for subject in subjects_list:
        heading = OTHER
        for prefix, name in GROUPS:
            if subject.startswith(prefix + ":") or subject.startswith(prefix + "("):
                heading = name
                break
        # Strip any conventional "type:" / "type(scope):" prefix for display.
        if re.match(r"^[a-z]+(\([^)]+\))?:\s", subject):
            subject = subject.split(":", 1)[1].strip()
        grouped.setdefault(heading, []).append(subject)
    return grouped


def render(version: str, date: str, grouped: dict[str, list[str]]) -> str:
    lines = [f"## [{version}] - {date}", ""]
    order = ["Added", "Fixed", "Changed", "Documentation"]
    for heading in order:
        items = grouped.get(heading)
        if not items:
            continue
        lines.append(f"### {heading}")
        lines += [f"- {item}" for item in items]
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="changelog",
        description="Build a CHANGELOG section from git history.",
    )
    parser.add_argument("path", nargs="?", default=".", help="repo directory")
    parser.add_argument("--since", help="tag to start from (default: latest tag)")
    parser.add_argument("--version", default="Unreleased", help="version for the heading")
    parser.add_argument("--out", help="CHANGELOG.md to prepend to")
    args = parser.parse_args(argv)

    repo = pathlib.Path(args.path)
    if not (repo / ".git").exists():
        print(f"changelog: not a git repo: {args.path}", file=sys.stderr)
        return 1
    since = args.since if args.since is not None else latest_tag(repo)
    try:
        grouped = group(subjects(repo, since))
    except RuntimeError as exc:
        print(f"changelog: {exc}", file=sys.stderr)
        return 1
    section = render(args.version, datetime.date.today().isoformat(), grouped)

    if args.out:
        out_path = repo / args.out
        existing = out_path.read_text() if out_path.is_file() else "# Changelog\n\n"
        if existing.startswith("# Changelog\n"):
            header, rest = existing.split("\n", 1)
            out_path.write_text(header + "\n\n" + section + rest.lstrip("\n"))
        else:
            out_path.write_text(section + existing)
        print(f"prepended to {args.out} ({len(grouped)} group(s), since {since or 'start'})")
    else:
        print(section, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
