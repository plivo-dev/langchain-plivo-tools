from unittest.mock import MagicMock, patch

import pytest
from langchain_core.tools import ToolException

from langchain_plivo_tools import PlivoMakeCallTool


def _clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "PLIVO_AUTH_ID",
        "PLIVO_AUTH_TOKEN",
        "PLIVO_FROM_NUMBER",
        "PLIVO_ANSWER_URL",
        "PLIVO_ANSWER_METHOD",
    ):
        monkeypatch.delenv(name, raising=False)


def _tool(**overrides: object) -> PlivoMakeCallTool:
    kwargs: dict[str, object] = {
        "auth_id": "id",
        "auth_token": "secret",
        "from_number": "+14150000000",
        "answer_url": "https://example.com/answer.xml",
    }
    kwargs.update(overrides)
    return PlivoMakeCallTool(**kwargs)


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


def test_make_call_raises_when_no_request_uuid(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_env(monkeypatch)
    tool = _tool()
    response = MagicMock()
    response.request_uuid = None
    client = MagicMock()
    client.calls.create.return_value = response
    with patch("plivo.RestClient", return_value=client):
        with pytest.raises(ToolException, match="did not return a request UUID"):
            tool.invoke({"to": "+14155551234"})


def test_make_call_wraps_sdk_error_as_tool_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_env(monkeypatch)
    tool = _tool()
    client = MagicMock()
    client.calls.create.side_effect = RuntimeError("boom")
    with patch("plivo.RestClient", return_value=client):
        with pytest.raises(ToolException, match="failed to place the call"):
            tool.invoke({"to": "+14155551234"})


def test_answer_url_merges_existing_query_params(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_env(monkeypatch)
    tool = _tool(answer_url="https://example.com/answer.xml?lang=en&voice=Polly")
    result = tool._answer_url_with_message("hello there")
    assert "lang=en" in result
    assert "voice=Polly" in result
    assert "message=hello+there" in result


def test_answer_url_unchanged_when_message_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_env(monkeypatch)
    tool = _tool(answer_url="https://example.com/answer.xml?lang=en")
    result = tool._answer_url_with_message(None)
    assert result == "https://example.com/answer.xml?lang=en"
    assert "message=" not in result


def test_non_str_request_uuid_is_coerced(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = _tool()
    response = MagicMock()
    response.request_uuid = 12345
    client = MagicMock()
    client.calls.create.return_value = response
    with patch("plivo.RestClient", return_value=client):
        result = tool.invoke({"to": "+14155551234"})
    assert result == "12345"
    assert isinstance(result, str)


def test_answer_method_defaults_to_get(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = _tool()
    assert tool.answer_method == "GET"
    response = MagicMock()
    response.request_uuid = "abc"
    client = MagicMock()
    client.calls.create.return_value = response
    with patch("plivo.RestClient", return_value=client):
        tool.invoke({"to": "+14155551234"})
    assert client.calls.create.call_args.kwargs["answer_method"] == "GET"


def test_answer_method_overridable_to_post(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = _tool(answer_method="POST")
    assert tool.answer_method == "POST"
    response = MagicMock()
    response.request_uuid = "abc"
    client = MagicMock()
    client.calls.create.return_value = response
    with patch("plivo.RestClient", return_value=client):
        tool.invoke({"to": "+14155551234"})
    assert client.calls.create.call_args.kwargs["answer_method"] == "POST"


def test_answer_method_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    monkeypatch.setenv("PLIVO_ANSWER_METHOD", "POST")
    tool = PlivoMakeCallTool(
        auth_id="id",
        auth_token="secret",
        from_number="+14150000000",
        answer_url="https://example.com/answer.xml",
    )
    assert tool.answer_method == "POST"
