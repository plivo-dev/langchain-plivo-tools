"""Tools for sending SMS messages and placing calls through Plivo."""

from __future__ import annotations

import os
import warnings
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool, BaseToolkit, ToolException
from pydantic import BaseModel, Field, PrivateAttr, SecretStr

if TYPE_CHECKING:
    from plivo import RestClient

#: Plivo-hosted Answer URL that returns the Plivo XML passed in its ``xml``
#: query parameter. ``PlivoMakeCall`` uses it unless an Answer URL is set.
DEFAULT_ANSWER_URL = "https://www.plivo.com/api/answer-url"

# The hosted Answer URL rejects an ``xml`` parameter longer than this.
_MAX_ANSWER_XML_CHARS = 8000


class PlivoSendMessageInput(BaseModel):
    """Input for the Plivo send message tool."""

    body: str = Field(
        description="The text of the message to send, up to 1600 characters."
    )
    to: str = Field(
        description=(
            "The destination phone number in E.164 format, for example +14155551234."
        )
    )


class PlivoSendMessage(BaseTool):
    """Send an SMS text message through Plivo.

    Set the ``PLIVO_AUTH_ID``, ``PLIVO_AUTH_TOKEN`` and ``PLIVO_FROM_NUMBER``
    environment variables, or pass ``auth_id``, ``auth_token`` and
    ``from_number`` when constructing the tool.
    """

    name: str = "plivo_send_message"
    description: str = (
        "Send an SMS text message through Plivo. Provide the message body and a "
        "destination phone number in E.164 format such as +14155551234."
    )
    args_schema: type[BaseModel] = PlivoSendMessageInput

    auth_id: str = ""
    auth_token: SecretStr = SecretStr("")
    from_number: str = ""

    _client: RestClient | None = PrivateAttr(default=None)

    def __init__(self, **kwargs: Any) -> None:
        """Resolve credentials from arguments or the environment."""
        kwargs.setdefault("auth_id", os.getenv("PLIVO_AUTH_ID", ""))
        kwargs.setdefault("auth_token", os.getenv("PLIVO_AUTH_TOKEN", ""))
        kwargs.setdefault("from_number", os.getenv("PLIVO_FROM_NUMBER", ""))
        super().__init__(**kwargs)
        missing = [
            name
            for name, value in (
                ("PLIVO_AUTH_ID", self.auth_id),
                ("PLIVO_AUTH_TOKEN", self.auth_token.get_secret_value()),
                ("PLIVO_FROM_NUMBER", self.from_number),
            )
            if not value
        ]
        if missing:
            raise ValueError(
                f"Missing Plivo credentials: {', '.join(missing)}. "
                "Set them as environment variables or pass them to the tool."
            )

    def _get_client(self) -> RestClient:
        """Build the Plivo client lazily and cache it on the instance.

        Construction is deferred until first use so a single underlying
        ``requests.Session`` is reused across calls rather than leaked per run.
        """
        if self._client is None:
            from plivo import RestClient

            self._client = RestClient(self.auth_id, self.auth_token.get_secret_value())
        return self._client

    def _run(
        self,
        body: str,
        to: str,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        """Send the message and return the Plivo message UUID."""
        client = self._get_client()
        try:
            response = client.messages.create(src=self.from_number, dst=to, text=body)
        except Exception as exc:
            raise ToolException(f"Plivo failed to send the message: {exc}") from exc
        message_uuid = getattr(response, "message_uuid", None)
        if isinstance(message_uuid, list) and message_uuid:
            return message_uuid[0]
        raise ToolException(
            "Plivo did not return a message UUID "
            f"(api_id={getattr(response, 'api_id', None)})."
        )


class PlivoMakeCallInput(BaseModel):
    """Input for the Plivo make call tool."""

    to: str = Field(
        description=(
            "The destination phone number in E.164 format, for example +14155551234."
        )
    )
    xml: str | None = Field(
        default=None,
        description=(
            "The Plivo XML to run when the call is answered, for example "
            "<Speak>Your order has shipped.</Speak>. The <Response> root is "
            "optional."
        ),
    )


class PlivoMakeCall(BaseTool):
    """Place a phone call through Plivo that runs the Plivo XML it is given.

    Set the ``PLIVO_AUTH_ID``, ``PLIVO_AUTH_TOKEN`` and ``PLIVO_FROM_NUMBER``
    environment variables, or pass ``auth_id``, ``auth_token`` and
    ``from_number`` when constructing the tool.

    By default the call uses ``DEFAULT_ANSWER_URL``, which Plivo hosts. The tool
    passes the ``xml`` argument to it unchanged in the ``xml`` query parameter,
    and the hosted URL validates it and returns it, wrapped in ``<Response>``
    when that root is missing. There is nothing to host. To use your own
    endpoint, set ``PLIVO_ANSWER_URL`` or pass ``answer_url``. The ``xml``
    argument, when given, is then added to that URL as an ``xml`` query
    parameter.

    The Answer URL is fetched with the HTTP method given by ``answer_method``
    (default ``"GET"``, also settable through the ``PLIVO_ANSWER_METHOD``
    environment variable).
    """

    name: str = "plivo_make_call"
    description: str = (
        "Place a phone call through Plivo to a destination number in E.164 format "
        "such as +14155551234. Pass the Plivo XML to run when it is answered, "
        "such as <Speak>Your order has shipped.</Speak>."
    )
    args_schema: type[BaseModel] = PlivoMakeCallInput

    auth_id: str = ""
    auth_token: SecretStr = SecretStr("")
    from_number: str = ""
    answer_url: str = DEFAULT_ANSWER_URL
    answer_method: str = "GET"

    _client: RestClient | None = PrivateAttr(default=None)

    def __init__(self, **kwargs: Any) -> None:
        """Resolve credentials and the Answer URL from arguments or the environment."""
        kwargs.setdefault("auth_id", os.getenv("PLIVO_AUTH_ID", ""))
        kwargs.setdefault("auth_token", os.getenv("PLIVO_AUTH_TOKEN", ""))
        kwargs.setdefault("from_number", os.getenv("PLIVO_FROM_NUMBER", ""))
        kwargs.setdefault(
            "answer_url", os.getenv("PLIVO_ANSWER_URL") or DEFAULT_ANSWER_URL
        )
        kwargs.setdefault("answer_method", os.getenv("PLIVO_ANSWER_METHOD", "GET"))
        super().__init__(**kwargs)
        missing = [
            name
            for name, value in (
                ("PLIVO_AUTH_ID", self.auth_id),
                ("PLIVO_AUTH_TOKEN", self.auth_token.get_secret_value()),
                ("PLIVO_FROM_NUMBER", self.from_number),
            )
            if not value
        ]
        if missing:
            raise ValueError(
                f"Missing Plivo credentials: {', '.join(missing)}. "
                "Set them as environment variables or pass them to the tool."
            )

    def _get_client(self) -> RestClient:
        """Build the Plivo client lazily and cache it on the instance.

        Construction is deferred until first use so a single underlying
        ``requests.Session`` is reused across calls rather than leaked per run.
        """
        if self._client is None:
            from plivo import RestClient

            self._client = RestClient(self.auth_id, self.auth_token.get_secret_value())
        return self._client

    def _answer_url_with_xml(self, xml: str | None) -> str:
        if self.answer_url == DEFAULT_ANSWER_URL:
            if not xml or not xml.strip():
                raise ToolException("Pass the Plivo XML to run on the call.")
            if len(xml) > _MAX_ANSWER_XML_CHARS:
                raise ToolException(
                    "The XML is too long for the hosted Answer URL. "
                    f"Keep it under {_MAX_ANSWER_XML_CHARS} characters."
                )
            return f"{DEFAULT_ANSWER_URL}?{urlencode({'xml': xml})}"
        if not xml:
            return self.answer_url
        parts = urlsplit(self.answer_url)
        query = dict(parse_qsl(parts.query))
        query["xml"] = xml
        return urlunsplit(
            (parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment)
        )

    def _run(
        self,
        to: str,
        xml: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        """Place the call and return the Plivo request UUID."""
        answer_url = self._answer_url_with_xml(xml)
        client = self._get_client()
        try:
            response = client.calls.create(
                from_=self.from_number,
                to_=to,
                answer_url=answer_url,
                answer_method=self.answer_method,
            )
        except Exception as exc:
            raise ToolException(f"Plivo failed to place the call: {exc}") from exc
        request_uuid = getattr(response, "request_uuid", None)
        if request_uuid:
            return request_uuid if isinstance(request_uuid, str) else str(request_uuid)
        raise ToolException(
            "Plivo did not return a request UUID "
            f"(api_id={getattr(response, 'api_id', None)})."
        )


class PlivoToolkit(BaseToolkit):
    """Every Plivo tool the current configuration supports.

    Convenience for handing an agent all of the Plivo tools at once rather
    than constructing each one by hand. The tools remain usable on their own
    and behave identically either way.

    Each tool resolves its own credentials from the environment, so a toolkit
    built with no arguments matches what the individual tools would do.
    Anything passed here is forwarded to every tool that accepts it.

    A tool whose configuration is incomplete is left out instead of raising,
    because ``PlivoMakeCall`` needs an Answer URL that an account using SMS
    alone has no reason to set. Every omission is reported through a warning
    naming the missing setting, so a tool absent from an agent stays
    traceable. Nothing being configurable is an error rather than a warning.
    """

    auth_id: str | None = None
    auth_token: SecretStr | None = None
    from_number: str | None = None
    answer_url: str | None = None
    answer_method: str | None = None

    def _shared_kwargs(self) -> dict[str, Any]:
        """Return only the settings supplied here.

        An empty string is a real value to a tool constructor and would
        suppress its environment fallback, so an unset field is omitted
        entirely rather than passed through.
        """
        pairs = (
            ("auth_id", self.auth_id),
            ("auth_token", self.auth_token),
            ("from_number", self.from_number),
        )
        return {name: value for name, value in pairs if value is not None}

    def get_tools(self) -> list[BaseTool]:
        """Build the configured tools, reporting any that were left out."""
        shared = self._shared_kwargs()
        call_kwargs = dict(shared)
        if self.answer_url is not None:
            call_kwargs["answer_url"] = self.answer_url
        if self.answer_method is not None:
            call_kwargs["answer_method"] = self.answer_method

        tools: list[BaseTool] = []
        omitted: list[str] = []

        try:
            tools.append(PlivoSendMessage(**shared))
        except ValueError as exc:
            omitted.append(f"PlivoSendMessage ({exc})")

        try:
            tools.append(PlivoMakeCall(**call_kwargs))
        except ValueError as exc:
            omitted.append(f"PlivoMakeCall ({exc})")

        if not tools:
            raise ValueError("No Plivo tool could be configured. " + " ".join(omitted))
        if omitted:
            warnings.warn(
                "Some Plivo tools are missing from the toolkit. " + " ".join(omitted),
                UserWarning,
                stacklevel=2,
            )
        return tools
