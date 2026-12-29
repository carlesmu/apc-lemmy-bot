"""Config file for sphinx."""
# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# ----------------------------------------------------------------------------
# -- Path setup --------------------------------------------------------------
# ----------------------------------------------------------------------------
# If extensions (or modules to document with autodoc) are in another
# directory, add these directories to sys.path here.
import pathlib
import sys

PROJECT = pathlib.Path(__file__).parents[2].resolve().as_posix()
print(f"- Project: {PROJECT}")

sys.path.insert(0, pathlib.Path(PROJECT).as_posix())

# ----------------------------------------------------------------------------
# -- Project information -----------------------------------------------------
# ----------------------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information
project = "apc-lemmy-bot"
project_copyright = "2023-2026, Carles Muñoz Gorriz"
author = "Carles Muñoz Gorriz <carlesmu@internautas.org>"
release = "0.10.2"

# ----------------------------------------------------------------------------
# -- General configuration ---------------------------------------------------
# ----------------------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration
extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "numpydoc",
    "sphinx.ext.doctest",
    "sphinx.ext.duration",
    "sphinx.ext.intersphinx",
    "sphinx.ext.viewcode",
    "sphinx_mdinclude",
]
templates_path = ["_templates"]
exclude_patterns: list[str] = []


# ----------------------------------------------------------------------------
# -- Options for manpage output ----------------------------------------------
# ----------------------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#confval-man_pages
man_pages = [
    (
        "usage",
        "apc-lemmy-bot",
        "Post supabase events to a Lemmy instance or show them",
        [author],
        "1",
    )
]
man_show_urls = False
man_make_section_directory = True

# ----------------------------------------------------------------------------
# -- Options for HTML output -------------------------------------------------
# ----------------------------------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output
html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]
html_context = {
    "display_github": False,  # Integrate GitHub
    "github_user": "carlesmu",  # Username
    "github_repo": "apc-lemmy-bot",  # Repo name
    "github_version": "main",  # Version
    "conf_py_path": "/docs/source/",  # Path in the checkout to the docs root
}


# ----------------------------------------------------------------------------
# -- Options for the theme ---------------------------------------------------
# ----------------------------------------------------------------------------
# https://sphinx-rtd-theme.readthedocs.io/en/stable/configuring.html
html_theme_options = {
    "logo_only": False,
    "prev_next_buttons_location": "bottom",
    "style_external_links": True,
    "vcs_pageview_mode": "",
    "flyout_display": "hidden",
    "version_selector": True,
    "language_selector": True,
    # Toc options
    "collapse_navigation": True,
    "sticky_navigation": True,
    "navigation_depth": 4,
    "includehidden": True,
    "titles_only": False,
}

# ----------------------------------------------------------------------------
# -- Options for extensions --------------------------------------------------
# ----------------------------------------------------------------------------

# sphinx.ext.autodoc and sphinx.ext.autosummary settings ----------------------
autosummary_generate = True
autodoc_member_order = "bysource"

# numpydoc settings ----------------------------------------------------------
# https://numpydoc.readthedocs.io/en/latest/install.html
numpydoc_use_plots = False
numpydoc_show_inherited_class_members = True
numpydoc_class_members_toctree = False
numpydoc_attributes_as_param_list = True
numpydoc_xref_param_typebool = True
# Validate only the checks that catch real documentation errors.
# Style checks (ES01, SA01, EX01, ...) are excluded on purpose: they
# require sections that add no value to this project.
numpydoc_validation_checks = {
    "PR01",  # All parameters are documented
    "PR02",  # No documented parameter that does not exist
    "PR09",  # Parameter descriptions end with a period
    "GL07",  # Sections are in the right order
}
# Silence validation for inherited methods from Exception / object.
# Everything else is validated, including internal helpers and our own
# __init__ / __eq__ / __hash__ methods.
# SQLAlchemy generates ORM constructors dynamically, so numpydoc cannot
# inspect their source code during validation (OSError).
numpydoc_validation_exclude = {
    r"\.database\.(Base|Info|Events|Images|Links|Tags|EventsExtended|EventsPosted)\.__init__$",
    r"\.__cause__$",
    r"\.__context__$",
    r"\.__delattr__$",
    r"\.__dir__$",
    r"\.__format__$",
    r"\.__ge__$",
    r"\.__getattribute__$",
    r"\.__getstate__$",
    r"\.__gt__$",
    r"\.__le__$",
    r"\.__lt__$",
    r"\.__ne__$",
    r"\.__new__$",
    r"\.__reduce_ex__$",
    r"\.__repr__$",
    r"\.__setattr__$",
    r"\.__sizeof__$",
    r"\.__str__$",
    r"\.__subclasshook__$",
    r"\.add_note$",
    r"\.with_traceback$",
}

# sphinx.ext.intersphinx settings --------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/extensions/intersphinx.html
intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "sqlalchemy": ("https://docs.sqlalchemy.org/en/20/", None),
}


# ----------------------------------------------------------------------------
# -- End of file -------------------------------------------------------------
# ----------------------------------------------------------------------------
