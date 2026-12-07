"""Tests for bump_version: semver arithmetic and file updates."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import pytest  # noqa: E402
from bump_version import bump, bump_package_json, bump_pyproject, main, parse  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def test_parse_and_bump():
    assert parse("1.2.3") == (1, 2, 3)
    assert bump("1.2.3", "patch") == "1.2.4"
    assert bump("1.2.3", "minor") == "1.3.0"
    assert bump("1.2.3", "major") == "2.0.0"
    assert bump("0.1.0", "minor") == "0.2.0"


def test_parse_rejects_bad_versions():
    for bad in ["1.2", "v1.2.3", "1.2.3.4", "1.2.x", ""]:
        with pytest.raises(ValueError):
            parse(bad)


def test_bump_pyproject(tmp_path):
    path = tmp_path / "pyproject.toml"
    path.write_text('[project]\nname = "x"\nversion = "0.1.0"\n')
    assert bump_pyproject(path, "0.1.1") == 'version = "0.1.0"'
    assert 'version = "0.1.1"' in path.read_text()
    assert 'name = "x"' in path.read_text()


def test_bump_pyproject_missing_version(tmp_path):
    path = tmp_path / "pyproject.toml"
    path.write_text('[project]\nname = "x"\n')
    with pytest.raises(ValueError):
        bump_pyproject(path, "0.1.1")


def test_bump_package_json(tmp_path):
    path = tmp_path / "package.json"
    path.write_text(json.dumps({"name": "x", "version": "1.0.0"}))
    assert bump_package_json(path, "1.0.1") == "1.0.0"
    assert json.loads(path.read_text())["version"] == "1.0.1"


def test_main_bumps_both_files(tmp_path, capsys):
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "0.2.0"\n')
    (tmp_path / "package.json").write_text(json.dumps({"version": "0.2.0"}))
    assert main(["--part", "minor", str(tmp_path)]) == 0
    assert 'version = "0.3.0"' in (tmp_path / "pyproject.toml").read_text()
    assert json.loads((tmp_path / "package.json").read_text())["version"] == "0.3.0"
    assert "0.2.0 -> 0.3.0" in capsys.readouterr().out


def test_main_explicit_version(tmp_path):
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "0.2.0"\n')
    assert main(["--to", "1.0.0", str(tmp_path)]) == 0
    assert 'version = "1.0.0"' in (tmp_path / "pyproject.toml").read_text()


def test_main_no_version_file(tmp_path):
    (tmp_path / "README.md").write_text("# x\n")
    assert main(["--part", "patch", str(tmp_path)]) == 1


def test_cli_missing_dir_exits_one(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "bump_version.py"), "--part", "patch", str(tmp_path / "nope")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
