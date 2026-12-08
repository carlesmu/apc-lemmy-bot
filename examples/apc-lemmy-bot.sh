#!/bin/sh
#
# Run apc-lemmy-bot using the project's virtual environment.
#
# Use this script when running apc-lemmy-bot from a repository
# checkout with its own Python virtual environment.
#
# If apc-lemmy-bot is installed in a Python environment
# accessible through python3, use apc-lemmy-bot-installed.sh
# instead.
#
# The script performs two operations:
# 1. Synchronize events from Supabase to the local database.
# 2. Synchronize events from the local database to Lemmy.
#
# The second operation is attempted even if the first one fails.
# In that case, the local database may contain outdated data.

set -u

PROJECT_DIR="$HOME/lemmy/apc-lemmy-bot"
PYTHON="$PROJECT_DIR/.venv/bin/python"
ENV_FILE="$HOME/.config/apc-lemmy-bot/env"

# Check that the environment file exists and is readable.
if [ ! -r "$ENV_FILE" ]; then
    echo "ERROR: Environment file not found or not readable: $ENV_FILE" >&2
    exit 1
fi

# Load and export environment variables.
set -a
# The environment file is external and cannot be inspected by ShellCheck.
# shellcheck disable=SC1090
. "$ENV_FILE"
set +a

# Allow Python to find the project package.
export PYTHONPATH="$PROJECT_DIR"

# Check that the virtual environment's Python interpreter exists.
if [ ! -x "$PYTHON" ]; then
    echo "ERROR: Python interpreter not found or not executable: $PYTHON" >&2
    exit 1
fi

EXIT_CODE=0

# Synchronize events from Supabase to the local database.
if ! "$PYTHON" -m apc_lemmy_bot db supabase database; then
    echo "ERROR: Supabase synchronization failed." >&2
    EXIT_CODE=1
fi

# Attempt to publish events from the local database to Lemmy,
# even if the previous synchronization failed.
if ! "$PYTHON" -m apc_lemmy_bot db database lemmy; then
    echo "ERROR: Lemmy synchronization failed." >&2
    EXIT_CODE=1
fi

exit "$EXIT_CODE"
