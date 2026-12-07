# agent-skill-release

A portable agent skill for shipping a release of a small open-source
project: pick the semver bump, update the version, build the changelog
from git history, verify the tests pass, tag and push, and confirm the
tag on GitHub. It works in Claude Code, Codex, and Gemini CLI as a
skill, and in ChatGPT or Gemini chat as a pasted playbook.

A release is a version number, a changelog, and a tag that all agree
with each other and with the code on the default branch. The skill
makes that the default: bump, changelog, verify, commit, tag, push,
confirm -- never tag first and fix later.

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-release.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/release` |
| Codex | `~/.codex/skills/release` |
| Gemini CLI | `~/.gemini/skills/release` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tools.

## Use the scripts directly

No Claude needed — the scripts are plain Python 3.9+, zero dependencies.

```bash
# Bump the version in pyproject.toml and/or package.json
python scripts/bump_version.py --part minor .
python scripts/bump_version.py --to 1.0.0 .

# Build the changelog section from commits since the last tag
python scripts/changelog.py . --version 0.2.0 --out CHANGELOG.md
```

`bump-version` exits `0` on success, `1` on error. `changelog` exits
`0` on success, `1` when the directory is not a git repo or git
fails.

## What it prevents

- A tag and a version file disagreeing — the most common release
  mistake.
- A changelog that is behind the commits, or missing entirely.
- Tagging a commit whose test suite never ran, or failed.
- Moving a pushed tag instead of shipping a patch version.

## Origin

Built from a real release loop: twenty-plus small CLIs released in a
single day, each going from `v0.1.0` to `v0.1.4` in small steps — a fix
landed, the version bumped one part, the changelog section was written
from the commits since the last tag, the suite was run, and the tag was
pushed and verified by cloning it back.

## Development

Tests need pytest (`pip install pytest`); `python -m unittest` finds
0 tests because the suite is plain test functions, not unittest.TestCase classes.

```bash
python -m pytest          # 17 tests
```

## License

MIT
