import pytest

import langchain_plivo_tools
from langchain_plivo_tools import (
    PlivoMakeCall,
    PlivoSendMessage,
    __all__,
)


def test_all() -> None:
    assert sorted(__all__) == sorted(
        [
            "PlivoMakeCall",
            "PlivoMakeCallInput",
            "PlivoSendMessage",
            "PlivoSendMessageInput",
            "PlivoToolkit",
            "__version__",
        ]
    )


@pytest.mark.parametrize(
    ("old", "current"),
    [
        ("PlivoSendMessageTool", PlivoSendMessage),
        ("PlivoMakeCallTool", PlivoMakeCall),
    ],
)
def test_renamed_class_still_importable(old: str, current: type) -> None:
    """The 0.1.0 names resolve to the renamed classes and warn once."""
    with pytest.warns(DeprecationWarning, match=old):
        assert getattr(langchain_plivo_tools, old) is current


def test_renamed_names_stay_out_of_all() -> None:
    assert "PlivoSendMessageTool" not in __all__
    assert "PlivoMakeCallTool" not in __all__


def test_unknown_attribute_still_raises() -> None:
    with pytest.raises(AttributeError):
        _ = langchain_plivo_tools.NotAThing
