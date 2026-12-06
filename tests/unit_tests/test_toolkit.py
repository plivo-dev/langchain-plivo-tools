import warnings

import pytest

from langchain_plivo_tools import PlivoMakeCall, PlivoSendMessage, PlivoToolkit
from langchain_plivo_tools.tools import DEFAULT_ANSWER_URL

_ALL_ENV = (
    "PLIVO_AUTH_ID",
    "PLIVO_AUTH_TOKEN",
    "PLIVO_FROM_NUMBER",
    "PLIVO_ANSWER_URL",
    "PLIVO_ANSWER_METHOD",
)


def _clear_env(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in _ALL_ENV:
        monkeypatch.delenv(name, raising=False)


def _set_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PLIVO_AUTH_ID", "MAXXXXXXXXXXXXXXXXXX")
    monkeypatch.setenv("PLIVO_AUTH_TOKEN", "secret-token")
    monkeypatch.setenv("PLIVO_FROM_NUMBER", "+14150000000")


def test_both_tools_when_fully_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    _set_credentials(monkeypatch)
    monkeypatch.setenv("PLIVO_ANSWER_URL", "https://example.com/answer")

    tools = PlivoToolkit().get_tools()

    assert [type(tool) for tool in tools] == [PlivoSendMessage, PlivoMakeCall]
    assert [tool.name for tool in tools] == ["plivo_send_message", "plivo_make_call"]


def test_credentials_alone_build_both_tools(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Calls default to the hosted Answer URL, so no Answer URL is needed."""
    _clear_env(monkeypatch)
    _set_credentials(monkeypatch)

    with warnings.catch_warnings():
        warnings.simplefilter("error")
        tools = PlivoToolkit().get_tools()

    assert [type(tool) for tool in tools] == [PlivoSendMessage, PlivoMakeCall]
    assert tools[1].answer_url == DEFAULT_ANSWER_URL


def test_no_configuration_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    with pytest.raises(ValueError, match="No Plivo tool could be configured"):
        PlivoToolkit().get_tools()


def test_arguments_are_forwarded_without_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _clear_env(monkeypatch)

    tools = PlivoToolkit(
        auth_id="auth-id-from-arguments",
        auth_token="another-token",
        from_number="+14151111111",
        answer_url="https://example.com/answer",
    ).get_tools()

    assert len(tools) == 2
    for tool in tools:
        assert tool.auth_id == "auth-id-from-arguments"
        assert tool.auth_token.get_secret_value() == "another-token"
        assert tool.from_number == "+14151111111"


def test_arguments_override_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    _set_credentials(monkeypatch)
    monkeypatch.setenv("PLIVO_ANSWER_URL", "https://example.com/from-env")

    tools = PlivoToolkit(answer_url="https://example.com/explicit").get_tools()

    call_tool = next(tool for tool in tools if isinstance(tool, PlivoMakeCall))
    assert call_tool.answer_url == "https://example.com/explicit"
    assert call_tool.auth_id == "MAXXXXXXXXXXXXXXXXXX"


def test_answer_method_is_forwarded(monkeypatch: pytest.MonkeyPatch) -> None:
    _clear_env(monkeypatch)
    _set_credentials(monkeypatch)

    tools = PlivoToolkit(
        answer_url="https://example.com/answer",
        answer_method="POST",
    ).get_tools()

    call_tool = next(tool for tool in tools if isinstance(tool, PlivoMakeCall))
    assert call_tool.answer_method == "POST"


def test_missing_credentials_omit_both_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    """An Answer URL alone is not enough, since both tools need credentials."""
    _clear_env(monkeypatch)
    with pytest.raises(ValueError, match="No Plivo tool could be configured"):
        PlivoToolkit(answer_url="https://example.com/answer").get_tools()
