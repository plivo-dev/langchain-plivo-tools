import os

import pytest

from langchain_plivo_tools import PlivoMakeCallTool

_REQUIRED = (
    "PLIVO_AUTH_ID",
    "PLIVO_AUTH_TOKEN",
    "PLIVO_FROM_NUMBER",
    "PLIVO_ANSWER_URL",
    "PLIVO_TO_NUMBER",
)


@pytest.mark.skipif(
    not all(os.getenv(name) for name in _REQUIRED),
    reason="Plivo credentials, answer URL or destination number not set",
)
def test_make_call_live() -> None:
    tool = PlivoMakeCallTool()
    result = tool.invoke({"to": os.environ["PLIVO_TO_NUMBER"]})
    assert result
