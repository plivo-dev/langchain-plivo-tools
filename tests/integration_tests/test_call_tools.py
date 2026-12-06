import os

import pytest

from langchain_plivo_tools import PlivoMakeCall

_REQUIRED = (
    "PLIVO_AUTH_ID",
    "PLIVO_AUTH_TOKEN",
    "PLIVO_FROM_NUMBER",
    "PLIVO_TO_NUMBER",
)


@pytest.mark.skipif(
    not all(os.getenv(name) for name in _REQUIRED),
    reason="Plivo credentials or destination number not set",
)
def test_make_call_live() -> None:
    tool = PlivoMakeCall()
    result = tool.invoke(
        {
            "to": os.environ["PLIVO_TO_NUMBER"],
            "xml": "<Speak>This is a test call.</Speak>",
        }
    )
    assert result
