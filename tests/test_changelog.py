"""Tests for changelog: grouping, --since, and --out prepend."""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from changelog import group, main, render  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


def make_repo(tmp_path, commits, tag_after=None):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "config", "user.email", "t@example.com")
    git(repo, "config", "user.name", "Tester")
    for i, message in enumerate(commits):
        (repo / f"f{i}.txt").write_text(f"{i}\n")
        git(repo, "add", ".")
        git(repo, "commit", "-m", message)
        if tag_after is not None and i == tag_after:
            git(repo, "tag", "v0.1.0")
    return repo


def test_grouping():
    grouped = group([
        "feat: add search",
        "fix: null crash",
        "docs: rewrite readme",
        "chore: bump deps",
        "feat(parser): support v3",
    ])
    assert grouped["Added"] == ["add search", "support v3"]
    assert grouped["Fixed"] == ["null crash"]
    assert grouped["Documentation"] == ["rewrite readme"]
    assert grouped["Changed"] == ["bump deps"]


def test_render_skips_empty_groups():
    text = render("0.2.0", "2026-12-07", {"Fixed": ["null crash"]})
    assert text.startswith("## [0.2.0] - 2026-12-07")
    assert "### Fixed" in text
    assert "### Added" not in text
    assert "- null crash" in text


def test_changelog_since_tag(tmp_path, capsys):
    repo = make_repo(tmp_path, ["feat: first", "fix: old bug", "feat: second", "fix: new bug"], tag_after=1)
    assert main([str(repo), "--since", "v0.1.0", "--version", "0.2.0"]) == 0
    out = capsys.readouterr().out
    assert "## [0.2.0]" in out
    assert "second" in out and "new bug" in out
    assert "first" not in out and "old bug" not in out


def test_changelog_defaults_to_latest_tag(tmp_path, capsys):
    repo = make_repo(tmp_path, ["feat: first", "feat: second"], tag_after=0)
    assert main([str(repo), "--version", "0.2.0"]) == 0
    out = capsys.readouterr().out
    assert "second" in out and "first" not in out


def test_changelog_no_tag_uses_all_history(tmp_path, capsys):
    repo = make_repo(tmp_path, ["feat: first", "fix: bug"])
    assert main([str(repo), "--version", "0.1.0"]) == 0
    out = capsys.readouterr().out
    assert "first" in out and "bug" in out


def test_changelog_out_prepends_after_header(tmp_path):
    repo = make_repo(tmp_path, ["feat: second"], tag_after=None)
    changelog = repo / "CHANGELOG.md"
    changelog.write_text("# Changelog\n\n## [0.1.0] - 2026-12-01\n\n### Added\n\n- first\n")
    assert main([str(repo), "--version", "0.2.0", "--out", "CHANGELOG.md"]) == 0
    text = changelog.read_text()
    assert text.startswith("# Changelog\n\n## [0.2.0]")
    assert text.index("## [0.2.0]") < text.index("## [0.1.0]")
    assert "second" in text


def test_changelog_not_a_repo(tmp_path):
    assert main([str(tmp_path), "--version", "0.1.0"]) == 1


def test_cli_stdout(tmp_path):
    repo = make_repo(tmp_path, ["fix: crash on empty input"])
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "changelog.py"), str(repo), "--version", "0.1.1"],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "### Fixed" in result.stdout
    assert "crash on empty input" in result.stdout
