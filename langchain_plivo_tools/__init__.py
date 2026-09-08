"""LangChain integration for Plivo."""

import warnings
from importlib import metadata
from typing import Any

from langchain_plivo_tools.tools import (
    PlivoMakeCall,
    PlivoMakeCallInput,
    PlivoSendMessage,
    PlivoSendMessageInput,
    PlivoToolkit,
)

try:
    __version__ = metadata.version("langchain-plivo-tools")
except metadata.PackageNotFoundError:
    __version__ = ""

__all__ = [
    "PlivoMakeCall",
    "PlivoMakeCallInput",
    "PlivoSendMessage",
    "PlivoSendMessageInput",
    "PlivoToolkit",
    "__version__",
]

_RENAMED_IN_0_2_0 = {
    "PlivoSendMessageTool": "PlivoSendMessage",
    "PlivoMakeCallTool": "PlivoMakeCall",
}


def __getattr__(name: str) -> Any:
    """Serve the 0.1.0 class names until they are removed in 0.3.0.

    Kept out of ``__all__`` so the old names stay working for existing
    installs without being advertised to new ones.
    """
    current = _RENAMED_IN_0_2_0.get(name)
    if current is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    warnings.warn(
        f"{name} is renamed to {current}. The old name still works and is "
        "scheduled for removal in 0.3.0.",
        DeprecationWarning,
        stacklevel=2,
    )
    return globals()[current]
