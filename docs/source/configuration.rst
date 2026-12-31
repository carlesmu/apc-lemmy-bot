Configuration architecture
==========================

This page describes the ownership and runtime lifecycle of application
configuration. It records the source precedence used by the configuration
provider and the command-line composition root.

Responsibilities
----------------

Configuration models, configuration loading and execution time are separate
concerns:

``apc_lemmy_bot.config``
    Defines immutable, framework-independent service and application
    configuration models. It does not read environment variables, load
    files or initialize clients.

``apc_lemmy_bot.config_provider``
    Reads external configuration at an explicit refresh boundary and
    publishes immutable :class:`~apc_lemmy_bot.config.ApplicationConfig`
    snapshots. Each provider instance owns its own snapshot.

``apc_lemmy_bot.context``
    Defines the immutable temporal reference for one logical execution.
    It does not contain application configuration.

CLI composition root
    Determines the selected operation, resolves only the configuration
    required by that operation, applies invocation-specific CLI options and
    injects concrete configuration objects into application services.

Configuration source precedence
--------------------------------

The effective value of each setting is selected using this precedence,
from highest to lowest priority:

1. **Explicit invocation values.** A command-line option or other explicit
   override applies only to the current invocation. The composition root
   passes explicitly supplied values to
   :meth:`~apc_lemmy_bot.config_provider.ConfigurationProvider.resolve`,
   which applies them before validating the selected configuration. They
   never mutate the provider's active source-derived snapshot or become
   persistent settings.
2. **Configuration file.** File values override environment variables.
   File-based loading is an extension point, but its format and default path
   have not yet been selected. Requesting the current
   :class:`~apc_lemmy_bot.config_provider.ConfigurationFileSource` raises
   :class:`~apc_lemmy_bot.config_provider.ConfigurationFileSourceNotImplementedError`.
3. **Environment variables.** The provider reads the process environment
   during each explicit refresh. It does not capture environment values
   during module import or provider construction.
4. **Built-in defaults.** Dataclass defaults are used when no higher-priority
   source supplies a value.

The resulting order is therefore::

    explicit invocation value
        > configuration file
        > environment variable
        > built-in default

The file source is intentionally not implemented yet. The existing
``~/.config/apc-lemmy-bot/env`` file is an external POSIX shell example that
users may load into their process environment. The Python package neither
executes nor interprets that script.

Provider lifecycle
------------------

A :class:`~apc_lemmy_bot.config_provider.ConfigurationProvider` belongs to
one application instance; it is not a module-level singleton. Configuration
is loaded only at explicit :meth:`~apc_lemmy_bot.config_provider.ConfigurationProvider.refresh`
or :meth:`~apc_lemmy_bot.config_provider.ConfigurationProvider.resolve`
boundaries. There are no file watchers or background polling tasks.

A refresh builds and validates a source-derived candidate snapshot before
publishing it. A successful refresh makes the new snapshot available to
subsequent logical executions. Existing operations retain the immutable
snapshot they already received. A failed refresh raises an error and leaves
the last successfully published snapshot unchanged.

The composition root uses ``resolve()`` for an operation that has explicit
command-line values. It reads the configured sources, merges invocation
values at the highest precedence, and validates the effective configuration
only after the merge. The returned immutable ``ApplicationConfig`` belongs
to that invocation. Explicit values are never written into the provider's
source-derived snapshot. When source values alone form a valid configuration,
``resolve()`` also publishes that source-derived snapshot; when they are
incomplete but invocation values complete the operation, the previous
provider snapshot remains active.

Operation-scoped requirements
-----------------------------

Each operation declares only the settings it actually needs through
:class:`~apc_lemmy_bot.config_provider.ApplicationConfigRequirements`.
Unused integrations are not resolved or validated and remain ``None`` in
the resulting :class:`~apc_lemmy_bot.config.ApplicationConfig`.

Examples:

.. list-table::
   :header-rows: 1

   * - Operation
     - Required configuration
   * - ``show``
     - Supabase and language
   * - ``post``
     - Supabase, Lemmy, posting interval and language
   * - ``db SUPABASE SHOW``
     - Supabase, local Database and language
   * - ``db SUPABASE DATABASE``
     - Supabase, local Database and language
   * - ``db DATABASE SHOW``
     - Local Database
   * - ``db DATABASE LEMMY``
     - Local Database and Lemmy
   * - ``db SUPABASE LEMMY``
     - Supabase, local Database, Lemmy and language

The exact requirements are determined from the selected execution path.
The provider resolves ``post_interval`` (``APC_DELAY``) and ``language``
(``APC_LANGCODE``) independently. A setting that is not required by an
operation is neither parsed nor validated and retains its built-in default.

Core service APIs receive concrete, non-optional configuration objects and
do not resolve missing values through global state.

Environment variable mapping
----------------------------

The provider recognizes the following existing environment variables when
the corresponding settings are required:

.. list-table::
   :header-rows: 1

   * - Environment variable
     - Configuration field
   * - ``APC_SUPABASE_URL``
     - ``SupabaseConfig.url``
   * - ``APC_SUPABASE_KEY``
     - ``SupabaseConfig.key``
   * - ``APC_BASE_EVENT_URL``
     - ``SupabaseConfig.base_event_url``
   * - ``APC_BASE_EVENT_IMG_URL``
     - ``SupabaseConfig.base_event_img_url``
   * - ``APC_LEMMY_INSTANCE``
     - ``LemmyConfig.instance``
   * - ``APC_LEMMY_USER``
     - ``LemmyConfig.user``
   * - ``APC_LEMMY_PASSWORD``
     - ``LemmyConfig.password``
   * - ``APC_LEMMY_COMMUNITY``
     - ``LemmyConfig.community``
   * - ``APC_LOCAL_DATABASE``
     - ``DatabaseConfig.url``
   * - ``APC_DELAY``
     - ``PostingConfig.post_interval_seconds``
   * - ``APC_LANGCODE``
     - ``PostingConfig.default_language_code``

The built-in Lemmy instance default is ``https://lemmy.ml``. The built-in
local database URL is ``sqlite:///apc_database.db``. Publication timing
settings retain the defaults documented by :class:`~apc_lemmy_bot.config.PostingConfig`.

Library usage
-------------

Library consumers do not need a configuration provider when they do not
need managed reload. They can construct immutable service configuration
objects directly and pass them to the operations they call. Core modules
remain independent of Typer and command-line initialization.
