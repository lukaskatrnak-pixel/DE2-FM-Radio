"""Sphinx configuration for the DE2-FM-Radio MicroPython project."""
import os
import sys
import time
import types

# Add src/ directory to Python path so autodoc can import project modules
sys.path.insert(0, os.path.abspath('../src'))

# Provide MicroPython-specific time helpers when building docs on CPython
for _mp_func in ('sleep_ms', 'ticks_ms', 'ticks_diff'):
    if not hasattr(time, _mp_func):
        setattr(time, _mp_func, lambda *args, **kwargs: 0)

# Provide a minimal real FrameBuffer base class so SH1106_I2C stays inspectable by autodoc
if 'framebuf' not in sys.modules:
    _framebuf = types.ModuleType('framebuf')

    class _FrameBuffer:
        """Minimal CPython stub for MicroPython's ``framebuf.FrameBuffer``."""
        def __init__(self, *args, **kwargs):
            pass

    _framebuf.FrameBuffer = _FrameBuffer
    _framebuf.MONO_VLSB = 0
    sys.modules['framebuf'] = _framebuf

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
autodoc_mock_imports = ['machine', 'micropython']

# Render both class docstring and __init__ docstring, in source-code order
autoclass_content = 'both'
autodoc_member_order = 'bysource'
autodoc_default_options = {
    'members': True,
    'undoc-members': True,
    'show-inheritance': True,
}

templates_path = ['_templates']
exclude_patterns = ['_build', 'Thumbs.db', '.DS_Store']

# -- Options for HTML output -------------------------------------------------
try:
    import sphinx_rtd_theme  # noqa: F401
    html_theme = 'sphinx_rtd_theme'
except ImportError:
    html_theme = 'alabaster'

html_static_path = []
