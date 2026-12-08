#!/bin/sh
#
# Run apc-lemmy-bot from cron and forward its output to the system logger.
#
# This wrapper preserves the execution script's exit status and
# forwards its output to the logger in real time.

set -u

# Path to the selected execution script.
# Choose either apc-lemmy-bot.sh or apc-lemmy-bot-installed.sh.
SCRIPT="/path/to/apc-lemmy-bot.sh"

LOGGER="/usr/bin/logger"
LOG_TAG="apc-lemmy-bot"

# Check that the execution script exists and is executable.
if [ ! -x "$SCRIPT" ]; then
    echo "ERROR: Script not found or not executable: $SCRIPT" >&2
    exit 1
fi

# Create a private temporary directory for the named pipe.
umask 077
TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/apc-lemmy-bot.XXXXXX") || {
    echo "ERROR: Could not create temporary directory." >&2
    exit 1
}

FIFO="$TMP_DIR/output"

# Remove temporary resources when the wrapper exits.
trap 'rm -rf "$TMP_DIR"' 0

# Create the named pipe.
if ! mkfifo "$FIFO"; then
    echo "ERROR: Could not create named pipe." >&2
    exit 1
fi

# Start the logger in the background.
"$LOGGER" -p cron.warning -t "$LOG_TAG" < "$FIFO" &
LOGGER_PID=$!

# Run the bot and preserve its exit status.
"$SCRIPT" > "$FIFO" 2>&1
EXIT_CODE=$?

# Wait for the logger to finish.
if wait "$LOGGER_PID"; then
    LOGGER_EXIT_CODE=0
else
    LOGGER_EXIT_CODE=$?
fi

# Treat a logging failure as an error if the bot succeeded.
if [ "$LOGGER_EXIT_CODE" -ne 0 ]; then
    echo "ERROR: Could not forward output to the system logger." >&2

    if [ "$EXIT_CODE" -eq 0 ]; then
        EXIT_CODE=1
    fi
fi

exit "$EXIT_CODE"
