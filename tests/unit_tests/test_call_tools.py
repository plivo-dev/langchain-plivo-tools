from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

import pytest
from langchain_core.tools import ToolException

from langchain_plivo_tools import PlivoMakeCall
from langchain_plivo_tools.tools import DEFAULT_ANSWER_URL


def _clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "PLIVO_AUTH_ID",
        "PLIVO_AUTH_TOKEN",
        "PLIVO_FROM_NUMBER",
        "PLIVO_ANSWER_URL",
        "PLIVO_ANSWER_METHOD",
    ):
        monkeypatch.delenv(name, raising=False)


def _tool(**overrides: object) -> PlivoMakeCall:
    kwargs: dict[str, object] = {
        "auth_id": "id",
        "auth_token": "secret",
        "from_number": "+14150000000",
        "answer_url": "https://example.com/answer.xml",
    }
    kwargs.update(overrides)
    return PlivoMakeCall(**kwargs)


def test_missing_settings_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    with pytest.raises(ValueError):
        PlivoMakeCall()


def _hosted_tool() -> PlivoMakeCall:
    return PlivoMakeCall(auth_id="id", auth_token="secret", from_number="+14150000000")


def _xml_param(url: str) -> str:
    parts = urlsplit(url)
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == DEFAULT_ANSWER_URL
    return parse_qs(parts.query)["xml"][0]


def test_answer_url_defaults_to_hosted_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    assert _hosted_tool().answer_url == DEFAULT_ANSWER_URL


def test_empty_answer_url_env_uses_hosted_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_env(monkeypatch)
    monkeypatch.setenv("PLIVO_ANSWER_URL", "")
    assert _hosted_tool().answer_url == DEFAULT_ANSWER_URL


def test_hosted_url_passes_xml_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = _hosted_tool()
    response = MagicMock()
    response.request_uuid = "abc"
    client = MagicMock()
    client.calls.create.return_value = response
    xml = '<Speak voice="WOMAN">Monitor is down.</Speak><Wait length="1"/>'
    with patch("plivo.RestClient", return_value=client):
        tool.invoke({"to": "+14155551234", "xml": xml})
    assert _xml_param(client.calls.create.call_args.kwargs["answer_url"]) == xml


def test_hosted_url_keeps_response_root(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    xml = "<Response><Speak>Hello</Speak></Response>"
    assert _xml_param(_hosted_tool()._answer_url_with_xml(xml)) == xml


@pytest.mark.parametrize("xml", [None, "", "   "])
def test_hosted_url_without_xml_raises(
    monkeypatch: pytest.MonkeyPatch, xml: str | None
) -> None:
    _clear_env(monkeypatch)
    client = MagicMock()
    args = {"to": "+14155551234"} if xml is None else {"to": "+14155551234", "xml": xml}
    with patch("plivo.RestClient", return_value=client):
        with pytest.raises(ToolException, match="Plivo XML to run"):
            _hosted_tool().invoke(args)
    client.calls.create.assert_not_called()


def test_hosted_url_rejects_too_long_xml(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    with pytest.raises(ToolException, match="too long"):
        _hosted_tool()._answer_url_with_xml("<Speak>" + "x" * 8000 + "</Speak>")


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


def test_xml_appended_to_answer_url(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    tool = _tool()
    response = MagicMock()
    response.request_uuid = "abc"
    client = MagicMock()
    client.calls.create.return_value = response
    with patch("plivo.RestClient", return_value=client):
        tool.invoke({"to": "+14155551234", "xml": "<Speak>Hi</Speak>"})
    called_url = client.calls.create.call_args.kwargs["answer_url"]
    assert parse_qs(urlsplit(called_url).query)["xml"] == ["<Speak>Hi</Speak>"]
    assert "message=" not in called_url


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
    result = tool._answer_url_with_xml("<Speak>Hi</Speak>")
    query = parse_qs(urlsplit(result).query)
    assert query == {"lang": ["en"], "voice": ["Polly"], "xml": ["<Speak>Hi</Speak>"]}


def test_answer_url_unchanged_when_xml_none(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_env(monkeypatch)
    tool = _tool(answer_url="https://example.com/answer.xml?lang=en")
    result = tool._answer_url_with_xml(None)
    assert result == "https://example.com/answer.xml?lang=en"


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
    tool = PlivoMakeCall(
        auth_id="id",
        auth_token="secret",
        from_number="+14150000000",
        answer_url="https://example.com/answer.xml",
    )
    assert tool.answer_method == "POST"
