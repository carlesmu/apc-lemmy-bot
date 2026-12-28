[![License: AGPLv3+](https://img.shields.io/badge/License-AGPLv3+-blue.svg)](https://www.gnu.org/licenses/agpl-3.0)
[![Python Version from PEP 621 TOML](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fcarlesmu%2Fapc-lemmy-bot%2Fmain%2Fpyproject.toml)](#)
[![Documentation](https://img.shields.io/badge/apc--lemmy--bot-docs-blue)](https://carlesmu.github.io/apc-lemmy-bot/)
[![Latest release](https://img.shields.io/github/v/release/carlesmu/apc-lemmy-bot)](https://github.com/carlesmu/apc-lemmy-bot/releases/latest)
[![Release date](https://img.shields.io/github/release-date/carlesmu/apc-lemmy-bot)](https://github.com/carlesmu/apc-lemmy-bot/releases/latest)

[![CI](https://github.com/carlesmu/apc-lemmy-bot/actions/workflows/python-package.yml/badge.svg?branch=main)](https://github.com/carlesmu/apc-lemmy-bot/actions/workflows/python-package.yml)
[![Coverage](https://codecov.io/gh/carlesmu/apc-lemmy-bot/branch/main/graph/badge.svg)](https://codecov.io/gh/carlesmu/apc-lemmy-bot)
[![GitHub commits since latest release](https://img.shields.io/github/commits-since/carlesmu/apc-lemmy-bot/latest)](https://github.com/carlesmu/apc-lemmy-bot/commits/)

# apc-lemmy-bot

A Python CLI that reads "events" from a Supabase database and posts them
to a Lemmy community, or shows them locally.

The bot is designed for automated, scheduled execution (e.g. via cron).
It fetches the events for a given date, formats them with Markdown, and
publishes them to Lemmy. It also keeps a local SQLite copy of the events,
so it can post from the database when Supabase is unavailable, or avoid
posting the same event twice.

## Installation

`apc-lemmy-bot` is not published on PyPI. Clone the repository and
install the dependencies:

    git clone https://github.com/carlesmu/apc-lemmy-bot.git
    cd apc-lemmy-bot
    python -m venv .venv
    .venv/bin/pip install poetry
    poetry install --no-root

Alternatively, install from the `.whl` or `.tar.gz` asset of the
[latest release](https://github.com/carlesmu/apc-lemmy-bot/releases/latest).

<!--
Use an HTML anchor instead of a Markdown fragment link here because
sphinx-mdinclude converts Markdown fragment links into Sphinx references,
which require an explicit Sphinx label.
Wrap the paragraph in a div so sphinx-mdinclude generates a raw HTML block
instead of an inline raw-html-md role that triggers a Docutils warning.
-->

<div>
Then follow <a href="#automated-execution-with-cron">Automated execution with cron</a>.
</div>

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

## Main dependencies

The runtime dependencies (with links to their source repositories) are
listed in the [runtime dependency list](CONTRIBUTING.md#main-dependencies).

## License

The project is licensed under the [GNU Affero General Public License v3.0
or later](https://github.com/carlesmu/apc-lemmy-bot/blob/main/LICENSE).

## Project policies

Please read the following documents before contributing:

- [Code of Conduct](https://github.com/carlesmu/apc-lemmy-bot/CODE_OF_CONDUCT.md)
  — principles and expected behaviour in all project spaces.
- [Contributing guidelines](https://github.com/carlesmu/apc-lemmy-bot/CONTRIBUTING.md)
  — contribution process, coding standards, and AI-assisted contributions.
- [Agent instructions](https://github.com/carlesmu/apc-lemmy-bot/blob/main/AGENTS.md)
  — development instructions, project conventions, tooling, and workflow
  requirements for AI coding agents.
