"""Sphinx configuration for the DE2-FM-Radio MicroPython project."""
import os
import sys
import time

# Add src/ directory to Python path so autodoc can import project modules
sys.path.insert(0, os.path.abspath('../src'))

# Provide MicroPython-specific time helpers when building docs on CPython
for _mp_func in ('sleep_ms', 'ticks_ms', 'ticks_diff'):
    if not hasattr(time, _mp_func):
        setattr(time, _mp_func, lambda *args, **kwargs: 0)

# -- Project information -----------------------------------------------------
project = 'DE2-FM-Radio'
copyright = '2026, Lukáš Katrňák, Aitken Alisher, Murat Assiya'
author = 'Lukáš Katrňák, Aitken Alisher, Murat Assiya'
release = '1.0'

# -- General configuration ---------------------------------------------------
extensions = [
    'sphinx.ext.autodoc',
    'sphinx.ext.viewcode',
]

# Mock MicroPython hardware modules unavailable on a desktop host
autodoc_mock_imports = ['machine', 'framebuf', 'micropython']

# Keep source definition order in generated API docs
autodoc_member_order = 'bysource'

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

# -- Options for HTML output -------------------------------------------------
try:
    import sphinx_rtd_theme  # noqa: F401
    html_theme = 'sphinx_rtd_theme'
except ImportError:
    html_theme = 'alabaster'

html_static_path = []
