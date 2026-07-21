import os

import pytest

from langchain_plivo_tools import PlivoSendMessageTool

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
def test_send_message_live() -> None:
    tool = PlivoSendMessageTool()
    result = tool.invoke(
        {
            "body": "langchain-plivo integration test",
            "to": os.environ["PLIVO_TO_NUMBER"],
        }
    )
    assert result
