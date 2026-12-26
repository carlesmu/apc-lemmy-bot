# Contributing to the project

Thank you for your interest in contributing! This document explains how
to contribute and what we expect from contributions.

Please also read the [Code of Conduct](CODE_OF_CONDUCT.md) and the
[AGENTS.md](AGENTS.md) file, which contains the detailed policy for
AI-assisted contributions.

## Human responsibility

Every contribution must be reviewed, understood, and signed off by a
human person who takes full responsibility for the content. Automated
systems (AI assistants, LLMs, code generators, bots) cannot sign off,
cannot submit pull requests, and cannot be listed as the author of a
commit.

An AI system must **never** be listed as the author or co-author of a
commit. If you used an AI assistant, disclose it with an `Assisted-by:`
trailer instead (see below).

## Disclosing AI/LLM assistance

If you used an AI assistant, LLM, or other automated system to help
produce a contribution (code, tests, documentation, translation,
review), **you must disclose it** with an `Assisted-by:` trailer in
the commit message. The human contributor is responsible for reviewing
and understanding the content before submitting it.

Format:

    Assisted-by: <Tool Name> [<Model Version>] (<Date>) [<URL>]

Fields:

- `<Tool Name>`: required. The name of the tool.
- `<Model Version>`: optional. Include it if you know the exact version.
  Omit it otherwise.
- `<Date>`: required. Use the `YYYY-MM` format (year and month only).
  Do not include the day. This format is mandatory regardless of the
  actual day or duration of the assistance.
- `<URL>`: optional. A canonical URL for the tool or model.

If you did not use any automated system, you do not need to add an
`Assisted-by` trailer.

See [AGENTS.md](AGENTS.md) for the full AI disclosure policy, including
how to record the human review.

## Development workflow

### Main dependencies

- [python3](https://www.python.org/):
  [python source](https://github.com/python/).
- pythorhead:
  [pythorhead source](https://github.com/db0/pythorhead).
- [sqlalchemy](https://www.sqlalchemy.org/):
  [sqlalchemy source](https://github.com/sqlalchemy/sqlalchemy).
- sqlalchemy-utils:
  [sqlalchemy-utils source](https://github.com/kvesteri/sqlalchemy-utils).
- [supabase](https://supabase.com/docs/reference/python/introduction):
  [supabase-py source](https://github.com/supabase-community/supabase-py).
- [typer](https://typer.tiangolo.com/):
  [typer source](https://github.com/fastapi/typer).

### Development dependencies

- [commitizen](https://commitizen-tools.github.io/commitizen/):
  [commitizen source](https://github.com/commitizen-tools/commitizen).
- [fawltydeps](https://tweag.github.io/FawltyDeps/):
  [fawltydeps source](https://github.com/tweag/FawltyDeps).
- [mypy](https://www.mypy-lang.org/):
  [mypy source](https://github.com/python/mypy).
- [poetry](https://python-poetry.org/):
  [poetry source](https://github.com/python-poetry/poetry).
- [pre-commit](https://pre-commit.com/):
  [pre-commit source](https://github.com/pre-commit/pre-commit).
- [pydocstyle](http://www.pydocstyle.org/):
  [pydocstyle source](https://github.com/PyCQA/pydocstyle).
- [pylint](https://pylint.org/):
  [pylint source](https://github.com/pylint-dev/pylint).
- [ruff](https://docs.astral.sh/ruff/):
  [ruff source](https://github.com/astral-sh/ruff).
- [taskipy](https://github.com/taskipy/taskipy):
  [taskipy source](https://github.com/taskipy/taskipy).

### System dependencies

- [GNU Make](https://www.gnu.org/software/make/):
  [GNU Make source](https://git.savannah.gnu.org/cgit/make.git).
- [ShellCheck](https://www.shellcheck.net/):
  [ShellCheck source](https://github.com/koalaman/shellcheck).

GNU Make is required to build the Sphinx documentation using the
targets defined in `docs/Makefile` (`make html` and `make man`). It
must be installed separately from the Python dependencies.

`ShellCheck` is required to run the complete lint task
(`poetry run task lint`).

On Debian/Ubuntu, install both tools with:

    sudo apt-get install -y make shellcheck

### Initial clone

Note: depending on the OS, you should use either a `Script` or a `bin`
directory. Also, if `poetry` is not in your system, you can call it
using `.venv/bin/poetry`.

1. Clone the repository:

       git clone https://github.com/carlesmu/apc-lemmy-bot.git
       cd apc-lemmy-bot

2. Create a virtual environment and install Poetry in it:

       python -m venv .venv
       .venv/bin/pip install poetry

3. Install the dependencies:

       poetry install --no-root

   This installs the main dependencies and the `dev` group.

4. The `pyproject.toml` defines four dependency groups:

   - `main`: the dependencies needed to run `apc-lemmy-bot` (installed
     in step 3).
   - `dev`: tools to build, test and maintain the package (installed in
     step 3).
   - `dev.docs`: Sphinx and the documentation tools (installed with
     `poetry install --with dev.docs`).
   - `dev.tools`: extra tools like `fawltydeps` (installed with
     `poetry install --with dev.tools`).

5. Install the pre-commit hooks:

       poetry run pre-commit install
       poetry run pre-commit install-hooks

### Common tasks

The project defines several `taskipy` tasks:

- Run the tests: `poetry run task test`
- Run all the linters: `poetry run task lint`
- Build the package (cx_Freeze + poetry build): `poetry run task build`
- Build the documentation (HTML + manpage): `poetry run task docs`
- Clean the build artifacts and caches: `poetry run task clean`
- Build everything (package + docs): `poetry run task build-all`

### Development cycle

1. Create a new branch for the change:

       git switch main
       git pull
       git switch -c <type>/<short-slug>

   Follow the branch naming conventions defined below.

2. Optimize/modify/test changes. Run the test suite with:

       poetry run ruff format
       poetry run task lint
       poetry run task test

   Add or update tests in `tests/` if your change affects behaviour.

3. Add changes and commit them:

       git add [files]
       poetry run cz commit

   Follow the commit message conventions below.

4. If the commit was produced with the help of a generative AI tool,
   add the `Assisted-by:` trailer:

       git commit --amend --no-edit \
         --trailer "Assisted-by: <Tool Name> [<Model Version>] (<Date>) [<URL>]"

   See [AGENTS.md](AGENTS.md) for the full AI disclosure policy and the
   "Disclosing AI/LLM assistance" section above for the trailer format.

5. If you want to add this change to the changelog, generate it:

       poetry run cz changelog --incremental

6. Open a pull request against `main` and get it merged once the CI
   passes and the change has been reviewed.

7. Delete the branch after the PR is merged.

### Release a new version

1. Make sure `main` is up to date and clean:

       git switch main
       git pull
       git status

2. Bump the version. This updates the version in `pyproject.toml`,
   `apc_lemmy_bot/__init__.py` and `docs/source/conf.py`, generates the
   changelog, creates a commit and a tag:

       poetry run cz bump

3. Push the commit and the tag:

       git push
       git push --tags

4. Clean the build artifacts:

       poetry run task clean

5. Build the distribution:

       poetry run task build

6. Validate the release without creating it:

       poetry run task release -- --dry-run

7. Create the GitHub release:

       poetry run task release

The release script extracts the release notes from `CHANGELOG.md`,
uploads the distribution files from `dist/` and adds a **Full Changelog**
link comparing the current release with the previous version tag.

The script requires `HEAD` to be tagged with the version defined in
`pyproject.toml`, and the GitHub release must not already exist.

## Commit messages

This project follows
[Conventional Commits](https://www.conventionalcommits.org/)
and uses Commitizen (`poetry run cz commit`) to create commit messages.

### Commit types

Use one of the following types:

- **`feat`**: introduce a new feature or capability in the application
  itself.
- **`fix`**: correct a bug in the application's existing functionality
  or behaviour.
- **`refactor`**: restructure code without changing its external behaviour.
- **`docs`**: add or update documentation.
- **`style`**: make code style changes that do not affect behaviour.
- **`perf`**: improve application performance.
- **`test`**: add, update, or correct tests.
- **`build`**: change the build system, packaging, or build dependencies.
- **`ci`**: change CI workflows, automation, or deployment pipelines.

**Important:** `feat`, `fix` and `refactor` are reserved exclusively
for changes to the application itself. They must not be used for
documentation, tests, CI, build configuration, packaging, or other
project infrastructure, even when those changes add capabilities or fix
problems in those areas.

Choose the type according to the primary purpose of the change.

### Commit scopes

Use one of these scopes:

- **`cli`**: command-line interface.
- **`core`**: application core functionality.
- **`tests`**: tests.
- **`docs`**: documentation.
- **`ci`**: continuous integration and deployment.
- **`scripts`**: project maintenance scripts.
- **`deps`**: dependencies.
- **`config`**: project configuration.

If a change affects several areas, choose the scope that best
represents its primary purpose.

### Branch names

Use the commit type as the branch prefix, followed by a short
description separated by a hyphen (for example, `fix/login-default`,
`docs/agents-md`, or `ci/publish-docs`).

## Code style

- Comments and user-facing messages in English.
- Tests with `pytest`.
- NumPy-style docstrings (`pydocstyle --convention=numpy`).
- Type annotations are required; mypy must pass.
- Use `ruff format`; line length is defined in `[tool.ruff]`.
- No trailing whitespace.

### CLI output and logging

Keep functional output separate from operational messages:

- **`stdout`** is reserved for functional output intended for the user
  or another program, such as event data and version information. Use
  Python's standard `print()` for simple output.
- **`stderr`** is used for operational progress, diagnostics, warnings,
  and errors. Use the standard `logging` module for these messages,
  with a module-level logger created using
  `logging.getLogger(__name__)`.
- Use `typer.echo()` when you need its specific terminal-output handling;
  it is not a replacement for ordinary `print()` calls.
- Use Rich for structured, formatted, or styled terminal output.

Use logging levels according to the purpose of each message:

- **`DEBUG`**: diagnostic details useful when investigating a problem.
- **`INFO`**: normal operational progress and status.
- **`WARNING`**: recoverable problems or unexpected conditions.
- **`ERROR`**: errors that prevent an operation from completing.
- **`CRITICAL`**: failures that prevent the application from continuing.

The CLI configures logging centrally in
`apc_lemmy_bot/cli/__main__.py`. Modules must not configure the root
logger or add logging handlers.

The `--silence` option suppresses informational progress messages
where explicitly handled. It must not suppress warnings, errors, or
functional CLI output.

When testing CLI output and logging:

- Use `capsys` to verify `stdout` and `stderr` separation.
- Use `caplog` to verify log levels, logger names, and messages.
- Check that `--silence` suppresses progress messages without hiding
  warnings or errors.

## License

By contributing, you agree that your contribution is licensed under
the GNU Affero General Public License v3.0 or later, the same license
as the project. See the [LICENSE](LICENSE) file for details.
