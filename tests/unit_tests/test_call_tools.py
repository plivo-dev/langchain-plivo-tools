from unittest.mock import MagicMock, patch

import pytest

from langchain_plivo import PlivoMakeCallTool


def _clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "PLIVO_AUTH_ID",
        "PLIVO_AUTH_TOKEN",
        "PLIVO_FROM_NUMBER",
        "PLIVO_ANSWER_URL",
    ):
        monkeypatch.delenv(name, raising=False)


def _tool() -> PlivoMakeCallTool:
    return PlivoMakeCallTool(
        auth_id="id",
        auth_token="secret",
        from_number="+14150000000",
        answer_url="https://example.com/answer.xml",
    )


def test_missing_settings_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    with pytest.raises(ValueError):
        PlivoMakeCallTool()


def test_answer_url_missing_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    with pytest.raises(ValueError, match="PLIVO_ANSWER_URL"):
        PlivoMakeCallTool(auth_id="id", auth_token="secret", from_number="+14150000000")


def test_make_call_returns_request_uuid(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = _tool()
    response = MagicMock()
    response.request_uuid = "99999999-8888-7777-6666-555555555555"
    client = MagicMock()
    client.calls.create.return_value = response
    with patch("plivo.RestClient", return_value=client):
        result = tool.invoke({"to": "+14155551234"})
    assert result == "99999999-8888-7777-6666-555555555555"
    client.calls.create.assert_called_once_with(
        from_="+14150000000",
        to_="+14155551234",
        answer_url="https://example.com/answer.xml",
        answer_method="GET",
    )


def test_message_appended_to_answer_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = _tool()
    response = MagicMock()
    response.request_uuid = "abc"
    client = MagicMock()
    client.calls.create.return_value = response
    with patch("plivo.RestClient", return_value=client):
        tool.invoke({"to": "+14155551234", "message": "monitor is down"})
    called_url = client.calls.create.call_args.kwargs["answer_url"]
    assert "message=monitor+is+down" in called_url


def test_make_call_raises_when_no_request_uuid(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = _tool()
    response = MagicMock()
    response.request_uuid = None
    client = MagicMock()
    client.calls.create.return_value = response
    with patch("plivo.RestClient", return_value=client):
        with pytest.raises(ValueError, match="did not return a request UUID"):
            tool.invoke({"to": "+14155551234"})
