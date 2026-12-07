---
name: release
description: "Ship a release of a small open-source project: pick the semver bump, update the version, build the changelog from git history, verify tests pass, tag and push, and confirm the tag on GitHub. Works in Claude Code, Codex, and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook. Use when a project is ready for v0.1.x / v1.0.0, when the changelog is out of date, or when a tag and the version file disagree."
---

# Release

A release is a version number, a changelog, and a tag that all agree
with each other and with the code on the default branch. The order
matters: bump, changelog, verify, commit, tag, push, confirm -- never
tag first and fix later.

## When to use it

- The project is ready for a new version (fix, feature, or breaking
  change).
- The CHANGELOG.md is behind the commits, or missing.
- A tag exists but the version file says something else.
- A previous release needs re-verifying after a fix.

## Workflow

### 1. Decide the version

Semver, `MAJOR.MINOR.PATCH`:

- **patch** (`0.1.0` -> `0.1.1`): bug fixes only, no new behaviour.
- **minor** (`0.1.0` -> `0.2.0`): new features, backwards compatible.
- **major** (`1.2.3` -> `2.0.0`): breaking changes.

Before 1.0, treat minor as the breaking-change signal: a breaking
change in a `0.x` project bumps minor, not patch. When in doubt, ask
the maintainer which part to bump -- do not guess a breaking change.

### 2. Bump the version

```bash
python scripts/bump_version.py --part minor .
python scripts/bump_version.py --to 1.0.0 .
```

Updates `version` in `pyproject.toml` and/or `package.json`, whichever
exist, to the same value. It prints `old -> new` per file. If the two
files disagree before the bump, stop and ask -- do not silently pick
one.

### 3. Build the changelog

```bash
python scripts/changelog.py . --version 0.2.0 --out CHANGELOG.md
```

Reads `git log <latest tag>..HEAD`, groups subjects by conventional
prefix (`feat:` -> Added, `fix:` -> Fixed, `docs:` -> Documentation,
anything else -> Changed), and prepends a `## [0.2.0] - <today>`
section after the `# Changelog` header. Merge commits are skipped.
Use `--since v0.1.0` to override the tag it starts from.

Read the section it wrote before committing. The grouping is
mechanical: if a commit message does not describe what changed, fix
the message's wording in the changelog by hand -- do not rewrite git
history for a released tag.

If there is no CHANGELOG.md yet, the script creates one with a
`# Changelog` header.

### 4. Verify before tagging

```bash
python -m pytest -q        # or npm test
python scripts/scan_secrets.py .   # if the project has one; never tag a secret
```

The suite must pass on the exact commit that will be tagged. A tag on
a failing commit is a release that does not work. If anything fails,
fix it and repeat steps 2-4 -- the version number stays the same, the
commit changes.

### 5. Commit, tag, push

```bash
git add pyproject.toml CHANGELOG.md
git commit -m "release: v0.2.0"
git tag -a v0.2.0 -m "v0.2.0"
git push origin main --tags
```

Use annotated tags (`-a`), with the tag message being the version.
The tag name is `v` + the version, exactly as it appears in the
version file and the changelog heading.

Rules:

- Never tag a commit that has not passed step 4.
- Never move or delete a tag that is already pushed. If the release
  is wrong, ship a new patch version instead.
- Never commit the version bump and the tag in the same breath without
  looking at `git status` first -- a stray file in the release commit
  ships with it.

### 6. Confirm on GitHub

After the push, check the tag exists and points at the right commit:

```bash
git ls-remote --tags origin
```

And read back the version file from the hosting side (fresh clone or
the file view). The release is done when the tag, the version file,
and the changelog heading all show the same version. If the project
publishes a GitHub Release as well, create it from the tag with the
changelog section as the notes -- through the web UI if API access is
blocked.

## Scripts

- `scripts/bump_version.py` -- stdlib-only semver bump for
  `pyproject.toml` / `package.json`, `--part` or `--to`, exit `0`/`1`.
- `scripts/changelog.py` -- stdlib-only changelog builder from `git
  log`, `--since` / `--version` / `--out`, exit `0`/`1`.

Both run on Python 3.9+ with no dependencies. Tests live in `tests/`
and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus two standalone scripts, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/release/`
- **Codex:** copy it to `~/.codex/skills/release/`
- **Gemini CLI:** copy it to `~/.gemini/skills/release/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the scripts in a terminal.

## Example: the release loop this skill was built from

Twenty-plus small CLIs were released this way in a single day, each
going from `v0.1.0` to `v0.1.4` in small steps: a fix landed, the
version bumped one part, the changelog section was written from the
commits since the last tag, the suite was run, and the tag was pushed
and verified by cloning it back. The loop's one recurring failure was
a version file and a tag disagreeing -- which is why step 6 exists.
