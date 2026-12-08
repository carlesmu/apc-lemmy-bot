#!/bin/sh
#
# Run an installed apc-lemmy-bot package.
#
# Use this script when apc-lemmy-bot is installed in the
# Python environment accessible through python3.
#
# If apc-lemmy-bot is not installed in that environment,
# use apc-lemmy-bot.sh instead. It runs the package from
# a repository checkout using its own Python virtual environment.
#
# The script performs two operations:
# 1. Synchronize events from Supabase to the local database.
# 2. Synchronize events from the local database to Lemmy.
#
# The second operation is attempted even if the first one fails.
# In that case, the local database may contain outdated data.
#
# The package and its dependencies must be installed in the
# Python environment used by python3.

set -u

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

EXIT_CODE=0

# Synchronize events from Supabase to the local database.
if ! python3 -m apc_lemmy_bot db supabase database; then
    echo "ERROR: Supabase synchronization failed." >&2
    EXIT_CODE=1
fi

# Attempt to publish events from the local database to Lemmy,
# even if the previous synchronization failed.
if ! python3 -m apc_lemmy_bot db database lemmy; then
    echo "ERROR: Lemmy synchronization failed." >&2
    EXIT_CODE=1
fi

exit "$EXIT_CODE"
