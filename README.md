[![License: AGPLv3+](https://img.shields.io/badge/License-AGPLv3+-blue.svg)](https://www.gu.org/licenses/agpl-3.0)
[![Python Version from PEP 621 TOML](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fcarlesmu%2Fapc-lemmy-bot%2Fmain%2Fpyproject.toml)](#)
[![Python](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/)

[![Latest release](https://img.shields.io/github/v/release/carlesmu/apc-lemmy-bot)](https://github.com/carlesmu/apc-lemmy-bot/releases/latest)
[![Release date](https://img.shields.io/github/release-date/carlesmu/apc-lemmy-bot)](https://github.com/carlesmu/apc-lemmy-bot/releases/latest)
[![GitHub commits since latest release](https://img.shields.io/github/commits-since/carlesmu/apc-lemmy-bot/latest)](https://github.com/carlesmu/apc-lemmy-bot/commits/)

# apc-lemmy-bot
Post supabase database events to a Lemmy instance.

## Automated execution with cron

The `examples/` directory contains standalone execution scripts and
an example environment configuration:

- `apc-lemmy-bot.sh`: execution from a repository checkout with a
  virtual environment.
- `apc-lemmy-bot-installed.sh`: execution using an installed Python
  package.
- `apc-lemmy-bot.env.example`: example environment configuration.

The `examples/cron/` directory contains:

- `apc-lemmy-bot-cron.sh`: cron wrapper with system logging.
- `apc-lemmy-bot.cron`: example crontab configuration.

Choose one execution method, adapt the example paths and configuration,
and install the corresponding cron entry.

**Note:** Both synchronization operations are attempted independently.
If the Supabase synchronization fails, the Lemmy synchronization is
still attempted and may publish outdated local data.

## License
GNU Affero General Public License 3.

## Project policies
Please read the following documents before contributing:

- [Code of Conduct](CODE_OF_CONDUCT.md) — principles and expected behaviour in all project spaces.
- [Contributing guidelines](CONTRIBUTING.md) — contribution process, coding standards, and AI-assisted contributions.
- [Agent instructions](AGENTS.md) — development instructions, project conventions, tooling, and workflow requirements for AI coding agents.

## Development

### Main dependencies
- [python3](https://www.python.org):
  [python source](https://github.com/python/).
- [supabase](https://supabase.com/docs/reference/python/introduction):
  [supabase-py source](https://github.com/supabase-community/supabase-py).
- pythorhead:
  [pythorhead source](https://github.com/db0/pythorhead).
- [typing-extension](https://typing-extensions.readthedocs.io/):
  [typing-extension source](https://github.com/python/typing_extensions).
- [sqlalchemy](https://www.sqlalchemy.org/):
  [sqlalchemy source](https://github.com/sqlalchemy/sqlalchemy).
- sqlalchemy-utils:
  [sqlalchemy-utils source](https://github.com/kvesteri/sqlalchemy-utils)


### Development dependencies
- [commitizen](https://commitizen-tools.github.io/commitizen/):
  [commitizen source](https://github.com/commitizen-tools/commitizen).
- [mypy](https://www.mypy-lang.org/):
  [mypy source](https://github.com/python/mypy).
- [poetry](https://python-poetry.org/):
  [poetry source](https://github.com/python-poetry/poetry)
- [pre-commit](https://pre-commit.com/):
  [pre-commit source](https://github.com/pre-commit/pre-commit).
- [pydocstyle](http://www.pydocstyle.org/):
  [pydocstyle source](https://github.com/PyCQA/pydocstyle).
- [pylint](https://pylint.org/):
  [pylint source](https://github.com/pylint-dev/pylint).
- [ruff](https://docs.astral.sh/ruff/)
  [ruff source](https://github.com/astral-sh/ruff).
- [ShellCheck](https://www.shellcheck.net/):
  [ShellCheck source](https://github.com/koalaman/shellcheck).
- taskipy:
  [taskipy source](https://github.com/taskipy/taskipy).

`ShellCheck` must be installed separately in the system to run
the complete lint task (`poetry run task lint`).
On Debian/Ubuntu, install it with:
```
sudo apt-get install -y shellcheck
```

### Initial clone
Note: depending on the OS, you should use either a `Scripts` or a `bin`
directory.
1. Clone the repository as described.
2. Create a virtual environment and install poetry in it with pip:
   ```
   cd apc-lemmy-bot
   python -m venv .venv
   .venv/bin/pip install poetry
   ```

3. We will use that `venv` for development and update the dependencies and
   the build system:
   ```
   .venv/bin/poetry install --no-root
   ```
4. We have defined three dependency groups in *pyproject.toml*:
   - The main dependencies, needed to run `apc-lemmy-bot`, and installed in
     step 3.
   - The dev dependencies, useful utilities to build and maintain the package,
     and installed in step 3.
   - Optional IDE dependencies for `Spyder`. Sometimes they are not
     automatically installed with poetry, if you encounter this problem,
     you can use:
    `.venv/bin/pip install spyder`
5. Install the *pre-commit* hooks:
   ```
   poetry run pre-commit install
   poetry run pre-commit install-hooks
   ```

### Development cycle
1. Create a new branch for the change:
   ```
   git switch main
   git pull
   git switch -c <type>/<short-slug>
   ```
   Use a Conventional Commit type as the branch prefix (`feat`, `fix`,
   `docs`, `refactor`, `test`, `chore`, `perf`, `build`, `ci`).
2. Optimize/modify/test changes. Run the test suite with:
   ```
   poetry run ruff format
   poetry run task test
   ```
   Add or update tests in `tests/` if your change affects behaviour.
3. Add changes and commit them
   ```
   git add [files]
   poetry run cz commit
   ```
   Use one of these scopes: `cli`, `core`, `tests`, `docs`, `ci`,
   `scripts`, `deps`, `config`. If the change affects several areas,
   pick the main one or omit the scope.
4. If the commit was produced with the help of a generative AI tool,
   add the `Assisted-by:` trailer:
   ```
   git commit --amend --no-edit \
     --trailer "Assisted-by: <Tool Name> [<Model Version>] (<Date>) [<URL>]"
   ```
   See `AGENTS.md` for the full AI disclosure policy and `CONTRIBUTING.md`
   for the authoritative `Assisted-by:` trailer format.

5. If you want to add this change to the changelog, generate it:
   ```
   poetry run cz changelog --incremental
   ```
6. Open a pull request against `main` and get it merged once the CI passes
   and the change has been reviewed.
7. Delete the branch after the PR is merged.

### Release a new version

1. Make sure `main` is up to date and clean:

   ```
   git switch main
   git pull
   git status
   ```

2. Bump the version. This updates the version in `pyproject.toml`,
   `apc_lemmy_bot/__init__.py` and `docs/source/conf.py`, generates the
   changelog, creates a commit and a tag:

   ```
   poetry run cz bump
   ```

3. Extract the release notes for the new version from `CHANGELOG.md`.
   The `awk` command prints the first `## v...` section and stops at
   the next one:

   ```
   awk '/^## v/{if (found) exit; found=1} found' CHANGELOG.md > /tmp/release_notes.md
   ```

4. Push the commit and the tag:

   ```
   git push
   git push --tags
   ```

5. Build the distribution:

   ```
   poetry run task build
   ```

6. Create the GitHub release with the release notes and the dist
files:

   ```
   gh release create "v$(poetry run cz version -p)" \
      --title "v$(poetry run cz version -p)" \
      -F /tmp/release_notes.md \
      dist/*
   ```
