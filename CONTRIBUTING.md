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
- `<Date>`: required. The date of the assistance, in `YYYY-MM-DD`
  format. A month (`YYYY-MM`) or a range (`YYYY-MM-DD..YYYY-MM-DD`) is
  acceptable when a single day doesn't reflect the work.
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
