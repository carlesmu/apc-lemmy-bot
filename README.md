[![License: GPLv3+](https://img.shields.io/badge/License-AGPLv3+-blue.svg)](https://www.gu.org/licenses/agpl-3.0)
[![Python Version from PEP 621 TOML](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fcarlesmu%2Fapc-lemmy-bot%2Fmain%2Fpyproject.toml)](#)
[![Python](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/)

[![GitHub Release](https://img.shields.io/github/v/release/carlesmu/apc-lemmy-bot)](https://github.com/carlesmu/apc-lemmy-bot/releases/latest)
[![GitHub Release Date](https://img.shields.io/github/release-date/carlesmu/apc-lemmy-bot)](#)
[![GitHub commits since latest release](https://img.shields.io/github/commits-since/carlesmu/apc-lemmy-bot/latest)](https://github.com/carlesmu/apc-lemmy-bot/commits/)

# apc-lemmy-bot
Post supabase database events to a Lemmy instance.

## License
GNU Affero General Public License 3.

## Development

### Main dependencies
- [python3](https://www.python.org):
  [python source](https://github.com/python/).
- [supabase](https://supabase.com/docs/reference/python/introduction):
  [supabase-py source](https://github.com/supabase-community/supabase-py).
- pythorhead:
  [pythorhead source](https://github.com/db0/pythorhead).
- [typing-extension](https://typing-extensions.readthedocs.io/):
  [typing-extensionsource](https://github.com/python/typing_extensions).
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
  [pre-commi source](https://github.com/pre-commit/pre-commit).
- [pydocstyle](http://www.pydocstyle.org/):
  [pydocstyle source](https://github.com/PyCQA/pydocstyle).
- [pylint](https://pylint.org/):
  [pylint source](https://github.com/pylint-dev/pylint).
- [ruff](https://docs.astral.sh/ruff/)
  [ruff source](https://github.com/astral-sh/ruff)
- taskipy:
  [taskipy source](https://github.com/taskipy/taskipy).


### Initial clone
Note: depending of the OS, you should use or a `Script` or a `bin` directory.
1. Clone the rep as stated
2. Create a virtual environment environment and install poetry in it with pip:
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
4. We have defined in our pyproject 3 groups:
   - The main dependencies, needed to run `apc-lemmy-bot`, and installed in
     step 3.
   - The dev dependencies, useful utilities to build and maintain the package,
     and installed in step 3.
   - an optional IDE dependencies for `spyder`. SOme times they are not
    autoupload with poetry, ig you are stuck with this problem, you can use:
    `.venv/bin/pip install spyder`
5. Install the precommit hooks:
   ```
   .venv/bin/poetry run pre-commit install
   .venv/bin/poetry run pre-commit install-hooks
   ```

### Development cycle
1. Create a new branch for the change:
   ```
   git switch -c <type>/<short-slug>
   ```
   Use a Conventional Commit type as the branch prefix (`feat`, `fix`,
   `docs`, `refactor`, `test`, `chore`, `perf`, `build`, `ci`).
2. Optimize/modify/test changes.
3. Add changes and commit them
   ```
   git add [files]
   .venv/bin/poetry run cz commit
   ```
   Use one of these scopes: `cli`, `core`, `tests`, `docs`, `ci`,
   `scripts`, `deps`, `config`. If the change touches several areas,
   pick the main one or omit the scope.
4. If the commit was produced with the help of a generative AI tool,
   add the `Assisted-by:` trailer:
   ```
   git commit --amend --no-edit \
       --trailer "Assisted-by: <tool> (<date>)"
   ```
   See `AGENTS.md` for the full AI disclosure policy.
5. If you want to add this change to the changelog, generate it:
   ```
   .venv/bin/poetry run cz changelog --incremental
   ```
6. Open a pull request against `main` and get it merged once the CI is
   green and the change has been reviewed.
7. Delete the branch after the PR is merged.

### Release a new version
It will generate the changelog and create the tag.
1. Test this order and modify options ( remember to remove `--dry-run`
   when it's ok):
   ```
   .venv/bin/poetry run cz bump -cc --dry-run
   ```
2. Create a pull request with the version bump and get it merged with
   `main`. Once merged, pull the changes locally:
   ```
   git switch main
   git push
   git pull
   ```
3. Build the distribution:
   ```
   .venv/bin/poetry run task build
   ```
   **Note:** Use `build-all` to build also the html pages.
4. Create the release and tag it. The order will add the dist files and the
   changelog to the gitlab distribution:
   ```
   .venv/bin/poetry run task release
   ```
