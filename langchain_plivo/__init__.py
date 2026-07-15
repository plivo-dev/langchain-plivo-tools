"""LangChain integration for Plivo."""

from importlib import metadata

from langchain_plivo.tools import (
    PlivoMakeCallInput,
    PlivoMakeCallTool,
    PlivoSendMessageInput,
    PlivoSendMessageTool,
)

try:
    __version__ = metadata.version(__package__)
except metadata.PackageNotFoundError:
    __version__ = ""

__all__ = [
    "PlivoMakeCallInput",
    "PlivoMakeCallTool",
    "PlivoSendMessageInput",
    "PlivoSendMessageTool",
    "__version__",
]
