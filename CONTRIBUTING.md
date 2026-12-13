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

See the [README.md](README.md) for the full development workflow,
including how to set up the development environment, how to create a
branch and commit with `cz commit`, how to add the `Assisted-by:`
trailer, and how to open a pull request.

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

## License

By contributing, you agree that your contribution is licensed under
the GNU Affero General Public License v3.0 or later, the same license
as the project. See the [LICENSE](LICENSE) file for details.
