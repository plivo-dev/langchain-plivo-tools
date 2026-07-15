"""LangChain integration for Plivo."""

from importlib import metadata

from langchain_plivo.tools import PlivoSendMessageInput, PlivoSendMessageTool

try:
    __version__ = metadata.version(__package__)
except metadata.PackageNotFoundError:
    __version__ = ""

__all__ = [
    "PlivoSendMessageInput",
    "PlivoSendMessageTool",
    "__version__",
]
