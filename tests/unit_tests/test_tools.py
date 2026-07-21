from unittest.mock import MagicMock, patch

import pytest
from langchain_core.tools import ToolException

from langchain_plivo_tools import PlivoSendMessageTool


def _clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("PLIVO_AUTH_ID", "PLIVO_AUTH_TOKEN", "PLIVO_FROM_NUMBER"):
        monkeypatch.delenv(name, raising=False)


def test_missing_credentials_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    with pytest.raises(ValueError):
        PlivoSendMessageTool()


def test_credentials_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PLIVO_AUTH_ID", "MAXXXXXXXXXXXXXXXXXX")
    monkeypatch.setenv("PLIVO_AUTH_TOKEN", "secret-token")
    monkeypatch.setenv("PLIVO_FROM_NUMBER", "+14150000000")
    tool = PlivoSendMessageTool()
    assert tool.auth_id == "MAXXXXXXXXXXXXXXXXXX"
    assert tool.from_number == "+14150000000"
    assert tool.auth_token.get_secret_value() == "secret-token"


def test_token_not_exposed_in_repr(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = PlivoSendMessageTool(
        auth_id="id", auth_token="secret-token", from_number="+14150000000"
    )
    assert "secret-token" not in repr(tool)


def test_constructor_args_override_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PLIVO_AUTH_ID", "env-id")
    monkeypatch.setenv("PLIVO_AUTH_TOKEN", "env-token")
    monkeypatch.setenv("PLIVO_FROM_NUMBER", "+10000000000")
    tool = PlivoSendMessageTool(
        auth_id="arg-id", auth_token="arg-token", from_number="+19999999999"
    )
    assert tool.auth_id == "arg-id"
    assert tool.auth_token.get_secret_value() == "arg-token"
    assert tool.from_number == "+19999999999"


def test_send_raises_when_no_message_uuid(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = PlivoSendMessageTool(
        auth_id="id", auth_token="secret", from_number="+14150000000"
    )
    response = MagicMock()
    response.message_uuid = []
    client = MagicMock()
    client.messages.create.return_value = response
    with patch("plivo.RestClient", return_value=client):
        with pytest.raises(ToolException, match="did not return a message UUID"):
            tool.invoke({"body": "hello", "to": "+14155551234"})


def test_send_returns_message_uuid(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = PlivoSendMessageTool(
        auth_id="id", auth_token="secret", from_number="+14150000000"
    )
    response = MagicMock()
    response.message_uuid = ["11111111-2222-3333-4444-555555555555"]
    client = MagicMock()
    client.messages.create.return_value = response
    with patch("plivo.RestClient", return_value=client):
        result = tool.invoke({"body": "hello", "to": "+14155551234"})
    assert result == "11111111-2222-3333-4444-555555555555"
    client.messages.create.assert_called_once_with(
        src="+14150000000", dst="+14155551234", text="hello"
    )


def test_send_wraps_sdk_error_as_tool_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_env(monkeypatch)
    tool = PlivoSendMessageTool(
        auth_id="id", auth_token="secret", from_number="+14150000000"
    )
    client = MagicMock()
    client.messages.create.side_effect = RuntimeError("boom")
    with patch("plivo.RestClient", return_value=client):
        with pytest.raises(ToolException, match="failed to send the message"):
            tool.invoke({"body": "hello", "to": "+14155551234"})


def test_client_is_cached_across_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = PlivoSendMessageTool(
        auth_id="id", auth_token="secret", from_number="+14150000000"
    )
    response = MagicMock()
    response.message_uuid = ["uuid"]
    client = MagicMock()
    client.messages.create.return_value = response
    with patch("plivo.RestClient", return_value=client) as rest_client:
        tool.invoke({"body": "hi", "to": "+14155551234"})
        tool.invoke({"body": "hi again", "to": "+14155551234"})
    assert rest_client.call_count == 1
