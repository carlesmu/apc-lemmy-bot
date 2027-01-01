{% if fullname == "apc_lemmy_bot.cli.common" %}
{{ fullname | escape | underline }}

.. automodule:: {{ fullname }}
   :members:
   :undoc-members:
   :special-members:
   :show-inheritance:
   :exclude-members: ArgDate, OptSupabaseUrl, OptSupabaseKey, OptBaseEventUrl, OptBaseEventImgUrl, OptLangcode

.. py:currentmodule:: apc_lemmy_bot.cli.common

.. py:type:: ArgDate

   Optional date argument for selecting the event date. Its value has type ``str | None``.

   Notes
   -----
   .. versionchanged:: 0.11.0
      Accept ``None`` so commands can defer the default date to their
      execution context.

.. py:type:: OptSupabaseUrl

   Optional Supabase database URL. Its value has type ``str | None``.

   Notes
   -----
   .. versionchanged:: 0.11.0
      Accept ``None`` and delegate environment-variable resolution to the
      configuration provider instead of Typer.

.. py:type:: OptSupabaseKey

   Optional Supabase database access key. Its value has type ``str | None``.

   Notes
   -----
   .. versionchanged:: 0.11.0
      Accept ``None`` and delegate environment-variable resolution to the
      configuration provider instead of Typer.

.. py:type:: OptBaseEventUrl

   Optional base URL for displaying events. Its value has type ``str | None``.

   Notes
   -----
   .. versionchanged:: 0.11.0
      Accept ``None`` and delegate environment-variable resolution to the
      configuration provider instead of Typer.

.. py:type:: OptBaseEventImgUrl

   Optional base URL for event images. Its value has type ``str | None``.

   Notes
   -----
   .. versionchanged:: 0.11.0
      Accept ``None`` and delegate environment-variable resolution to the
      configuration provider instead of Typer.

.. py:type:: OptLangcode

   Optional event language code in ISO 639 format. Its value has type ``str | None``.

   Notes
   -----
   .. versionchanged:: 0.11.0
      Accept ``None`` and delegate environment-variable resolution to the
      configuration provider instead of Typer.
{% else %}
{{ fullname | escape | underline }}

.. automodule:: {{ fullname }}
   :members:
   :undoc-members:
   :special-members:
   :show-inheritance:
{% endif %}
