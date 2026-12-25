------------
Command line
------------

Synopsis
--------

``apc_lemmy_bot [OPTIONS] COMMAND [ARGS]...``

Description
-----------

``apc_lemmy_bot`` posts events from a Supabase database to a Lemmy
instance, or shows them locally. It has three subcommands:

- ``post``: fetch the events for a given date and post them to a Lemmy
  community, with a configurable delay between posts.
- ``show``: fetch the events for a given date and print them to stdout
  (in JSON, plain text, or nothing).
- ``db``: fetch the events and store them in a local SQLite database,
  or post them from the local database to Lemmy, or show them.

Global options
--------------

``--version``
    Show the program version and exit.

``--help, -h``
    Show the help message and exit.

Subcommand ``post``
-------------------

``apc_lemmy_bot post [OPTIONS] [DATE]``

Post a day's events in a Lemmy community.

Arguments:

``DATE``
    The date to look for events (format ``YYYY-MM-DD``). Defaults to
    today.

Options:

``--langcode CODE``
    The ISO 639-1 language code of the event (e.g. ``en``, ``es``).

``--silence, -s``
    Do not print extra information.

``--version``
    Show the program version and exit.

``--help, -h``
    Show the help message and exit.

Supabase options:

``--sb-url, -u URL``
    The URL of the Supabase database.

``--sb-key, -k KEY``
    The key used to access the Supabase database.

``--ev-url URL``
    The base URL where the events are shown.

``--ev-img-url URL``
    The base URL where the images of the events are shown.

Lemmy options:

``--lm-user USER``
    The Lemmy user that will post the events.

``--lm-password PASSWORD``
    The password of the Lemmy user.

``--lm-community COMMUNITY``
    The Lemmy community where the events will be posted.

``--lm-instance URL``
    The base URL of the Lemmy instance.

``--delay, -d SECONDS``
    The delay in seconds between posts.

Subcommand ``show``
-------------------

``apc_lemmy_bot show [OPTIONS] [DATE]``

Show a day's events stored in a Supabase database.

Arguments:

``DATE``
    The date to look for events (format ``YYYY-MM-DD``). Defaults to
    today.

Options:

``--format, -f [json|txt|none]``
    The output format. Defaults to ``txt``.

``--langcode CODE``
    The ISO 639-1 language code of the event.

``--silence, -s``
    Do not print extra information.

``--version``
    Show the program version and exit.

``--help, -h``
    Show the help message and exit.

Supabase options: same as ``post``.

Subcommand ``db``
-----------------

``apc_lemmy_bot db [OPTIONS] FROM TO [DATE]``

Store events in the database or post or show them.

Arguments:

``FROM``
    Where to get the events (``SUPABASE`` or ``DATABASE``).

``TO``
    Where to store the events (``DATABASE``, ``LEMMY`` or ``SHOW``).
    Defaults to ``SHOW``.

``DATE``
    The date to look for events (format ``YYYY-MM-DD``). Defaults to
    today.

Options:

``--database URL``
    The local database URL. Defaults to ``sqlite:///apc_database.db``.

``--format, -f [json|txt|none]``
    The output format (only used with ``TO=SHOW``). Defaults to
    ``txt``.

``--langcode CODE``
    The ISO 639-1 language code of the event.

``--silence, -s``
    Do not print extra information.

``--version``
    Show the program version and exit.

``--help, -h``
    Show the help message and exit.

Supabase options: same as ``post``.

Lemmy options: same as ``post``, except ``--delay``.

Exit Status
-----------

``0``
    Success.

``1``
    An error occurred (e.g. cannot connect to Supabase or Lemmy, or
    invalid arguments).

Environment
-----------

``APC_SUPABASE_URL``
    The URL of the Supabase database.

``APC_SUPABASE_KEY``
    The key used to access the Supabase database.

``APC_BASE_EVENT_URL``
    The base URL where the events are shown.

``APC_BASE_EVENT_IMG_URL``
    The base URL where the images of the events are shown.

``APC_LOCAL_DATABASE``
    The local database URL. Defaults to ``sqlite:///apc_database.db``.

``APC_LEMMY_USER``
    The Lemmy user that will post the events.

``APC_LEMMY_PASSWORD``
    The password of the Lemmy user.

``APC_LEMMY_COMMUNITY``
    The Lemmy community where the events will be posted.

``APC_LEMMY_INSTANCE``
    The base URL of the Lemmy instance.

``APC_DELAY``
    The delay in seconds between posts.

``APC_LANGCODE``
    The ISO 639-1 language code of the event.

Files
-----

``apc_database.db``
    The default local SQLite database. Its location can be changed with
    the ``--database`` option or the ``APC_LOCAL_DATABASE`` environment
    variable.

Examples
--------

Post today's events to a Lemmy instance:

.. code-block:: console

   $ apc_lemmy_bot post --sb-url https://example.supabase.co \
       --sb-key <key> --lm-instance https://lemmy.ml \
       --lm-user myuser --lm-password mypassword \
       --lm-community mycommunity@lemmy.ml

Show today's events in the terminal:

.. code-block:: console

   $ apc_lemmy_bot show --sb-url https://example.supabase.co \
       --sb-key <key> --format txt

Store today's events in the local database:

.. code-block:: console

   $ apc_lemmy_bot db SUPABASE DATABASE \
       --sb-url https://example.supabase.co --sb-key <key>

Post a random event from the local database to Lemmy:

.. code-block:: console

   $ apc_lemmy_bot db DATABASE LEMMY \
       --lm-instance https://lemmy.ml --lm-user myuser \
       --lm-password mypassword --lm-community mycommunity@lemmy.ml

See Also
--------

- ``apc_lemmy_bot post --help``
- ``apc_lemmy_bot show --help``
- ``apc_lemmy_bot db --help``

History
-------

The project was started in 2023 to post events from a Supabase
database to a Lemmy instance. The first public release (v0.1.0) was
made in June 2023.
