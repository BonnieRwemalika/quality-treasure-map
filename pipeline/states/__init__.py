"""
State adapter registry.

Provides two public functions:

    get_state_adapter(state_code: str) -> BaseStateAdapter
        Return an instantiated adapter for the given two-letter state code.
        Raises KeyError if the state is not registered.

    list_active_states() -> list[str]
        Return sorted list of registered state codes.

Auto-discovery
--------------
On first import the registry scans every sub-package of ``pipeline.states``
(i.e. every directory inside this package that contains ``__init__.py``) and
calls that module's ``get_adapter()`` factory function to obtain the adapter
class.  Each state sub-package must expose::

    def get_adapter() -> BaseStateAdapter:
        ...
"""

import importlib
import logging
import os
import pkgutil
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pipeline.states.base import BaseStateAdapter

logger = logging.getLogger(__name__)

# Registry: state_code (upper) -> adapter instance
_REGISTRY: dict[str, "BaseStateAdapter"] = {}
_DISCOVERED = False


def _discover() -> None:
    """Auto-discover and register all state sub-packages."""
    global _DISCOVERED
    if _DISCOVERED:
        return
    _DISCOVERED = True

    package_dir = os.path.dirname(__file__)
    package_name = __name__  # "pipeline.states"

    for finder, name, is_pkg in pkgutil.iter_modules([package_dir]):
        if not is_pkg:
            # Skip plain modules (e.g. base.py) — only sub-packages
            continue

        module_path = f"{package_name}.{name}"
        try:
            module = importlib.import_module(module_path)
        except Exception as exc:
            logger.warning("Could not import state module %s: %s", module_path, exc)
            continue

        if not hasattr(module, "get_adapter"):
            logger.warning(
                "State module %s has no get_adapter() function — skipping",
                module_path,
            )
            continue

        try:
            adapter = module.get_adapter()
            code = adapter.state_code.upper()
            _REGISTRY[code] = adapter
            logger.debug("Registered state adapter: %s (%s)", code, type(adapter).__name__)
        except Exception as exc:
            logger.warning(
                "get_adapter() in %s raised an error: %s", module_path, exc
            )


def get_state_adapter(state_code: str) -> "BaseStateAdapter":
    """
    Return the adapter for *state_code* (case-insensitive).

    Raises
    ------
    KeyError
        If no adapter is registered for the given state code.
    """
    _discover()
    key = state_code.upper()
    if key not in _REGISTRY:
        available = ", ".join(sorted(_REGISTRY.keys())) or "(none)"
        raise KeyError(
            f"No adapter registered for state '{state_code}'. "
            f"Available states: {available}"
        )
    return _REGISTRY[key]


def list_active_states() -> list[str]:
    """Return a sorted list of registered state codes."""
    _discover()
    return sorted(_REGISTRY.keys())
