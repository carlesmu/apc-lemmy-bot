# AGENTS.md

## Project

`apc-lemmy-bot` is a Python CLI that reads "events" from a Supabase
database and posts them to a Lemmy instance (or shows them locally).
Entry point: `apc_lemmy_bot.__main__:main`.

## Tooling (run via Poetry)

- `poetry run task lint` — all linters (mypy, pylint, pydocstyle, codespell, ruff)
- `poetry run task test` — pytest with coverage
- `poetry run task build` — cx_Freeze + poetry build
- `poetry run task docs` — build Sphinx docs
- `poetry run cz commit` — create a Conventional Commit
- `poetry run cz changelog --incremental` — append unreleased entries to `CHANGELOG.md`

Do not call `pytest`, `ruff`, or `mypy` directly without the `poetry run` prefix.

## Git workflow

- Never commit directly to `main`.
- Create a branch before starting: `git switch -c <type>/<short-slug>`
  (e.g. `fix/login-default`, `docs/agents-md`, `refactor/cli-common`).
- The branch type should match the Conventional Commit type (`feat`, `fix`,
  `docs`, `refactor`, `test`, `style`, `perf`, `build`, `ci`).
- Use one of these scopes: `cli`, `core`, `tests`, `docs`, `ci`,
  `scripts`, `deps`, `config`. If the change affects several areas,
  pick the main one.
- Open a pull request against `main`. Use the PR description to explain
  the change and to record the AI disclosure (see below).
- Do not merge until the CI is green and a human has reviewed the PR.
- Do not force-push to `main`. Force-push is allowed only on your own
  feature branch before the PR is opened.
- Delete the branch after the PR is merged.

### Commit and AI disclosure

`cz commit` does not accept a `--trailer` option, so the `Assisted-by:`
trailer is added in a second step:

    poetry run cz commit
    git commit --amend --no-edit \
      --trailer "Assisted-by: <Tool Name> [<Model Version>] (<Date>) [<URL>]"

See `CONTRIBUTING.md` for the authoritative `Assisted-by:` trailer format.

The full AI disclosure (see below) goes in the pull request description,
not in the commit. The trailer is only the machine-readable summary.

## Conventions

- English only (code, comments, commits, docs, changelog).
- Commit messages: Conventional Commits, created with `cz commit`.
- Commit scopes: use one of `cli`, `core`, `tests`, `docs`, `ci`,
  `scripts`, `deps`, `config`. If the change touches several areas,
  pick the main one or omit the scope.
- Type annotations are required; mypy must pass.
- Docstrings: NumPy style (`pydocstyle --convention=numpy`).
- Use `ruff format`; line length is defined in `[tool.ruff]`.
- Do not use `assert` for control flow; raise explicit exceptions.
- Do not mutate the global `apc_lb_conf` outside `apc_lemmy_bot/cli/`.
- New public functions and classes must have tests under `tests/`.

## Structure

- `apc_lemmy_bot/event.py` — `Event`, `get_dated_events`, title/description logic.
- `apc_lemmy_bot/lemmy.py` — login, image upload, post creation.
- `apc_lemmy_bot/database.py` — SQLAlchemy models and the `Database` class.
- `apc_lemmy_bot/resilient_uuid.py` — UUID tolerant to malformed upstream values.
- `apc_lemmy_bot/cli/` — Typer commands (`post`, `show`, `db`).

## AI usage: mandatory disclosure

Any contribution produced with the help of a generative AI tool must be
disclosed. This includes code, tests, documentation, and configuration.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full policy and the
`Assisted-by:` format. This file is the quick reference; the
`CONTRIBUTING.md` is the authoritative one.

The disclosure must state:
- which tool(s) were used;
- what they produced (e.g. "generated the initial function", "suggested
  the refactor", "wrote the tests");
- which human reviewed and verified the result.
- When the PR author is also the human reviewer, identify them as
  `the PR author` instead of repeating their name. Their identity is
  already available from the PR metadata.
Trivial autocomplete or mechanical renames do not require disclosure.
When in doubt, disclose.

### Format A — in the pull request description (full disclosure)

    ## AI assistance

    Assisted-by: DeepSeek (2026-12)
    - Generated the initial `_truncate_at_word` helper and its tests.
    - Suggested the refactor of `nice_title` into smaller methods.
    - Human review: the PR author has reviewed the full PR and verified
      the changes.

### Format B — in the commit (trailer only)

The trailer goes on the last line of the commit body. `Assisted-by:`
names the tool. Do not sign on behalf of someone else.

    feat(event): improve nice_title truncation

    Split `nice_title` into smaller methods and add tests for
    abbreviations and initials.

    Assisted-by: DeepSeek (2026-12)

When both a PR and a commit are involved, the PR uses Format A and the
squashed commit (if any) uses Format B. The trailer is the minimum; the
PR description is the full record.

## Human review: mandatory

AI-assisted contributions are never merged without review by a human
maintainer. The reviewer must be able to explain the change in their own
words. If the contributor cannot explain a piece of the change, it is not
ready to merge.

When the PR author performs the human review, the PR description
may refer to them as `the PR author` without repeating their name.

The human who merges the contribution takes full responsibility for it.

## Do not

- Do not commit secrets. Use environment variables (`APC_*`).
- Do not bump versions manually; use `poetry run cz bump`.
- Do not edit `CHANGELOG.md` by hand; use `poetry run cz changelog --incremental`.
- Do not add TODOs to published documentation pages.
