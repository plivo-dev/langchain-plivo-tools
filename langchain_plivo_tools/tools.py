"""Tools for sending SMS messages and placing calls through Plivo."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from langchain_core.callbacks import CallbackManagerForToolRun
from langchain_core.tools import BaseTool, ToolException
from pydantic import BaseModel, Field, PrivateAttr, SecretStr

if TYPE_CHECKING:
    from plivo import RestClient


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


class PlivoSendMessageTool(BaseTool):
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
    message: str | None = Field(
        default=None,
        description=(
            "Optional text to speak on the call. It is added to the Answer URL as a "
            "message query parameter so the Answer XML can read it out."
        ),
    )


class PlivoMakeCallTool(BaseTool):
    """Place a phone call through Plivo.

    The call is answered using an Answer URL that returns Plivo XML. Set the
    ``PLIVO_AUTH_ID``, ``PLIVO_AUTH_TOKEN``, ``PLIVO_FROM_NUMBER`` and
    ``PLIVO_ANSWER_URL`` environment variables, or pass ``auth_id``,
    ``auth_token``, ``from_number`` and ``answer_url`` when constructing the tool.

    The Answer URL is fetched with the HTTP method given by ``answer_method``
    (default ``"GET"``, also settable through the ``PLIVO_ANSWER_METHOD``
    environment variable). GET is the default because the optional spoken text
    is passed to the Answer URL as a ``message`` query parameter, which the
    endpoint reads to build its Plivo XML response.
    """

    name: str = "plivo_make_call"
    description: str = (
        "Place a phone call through Plivo to a destination number in E.164 format "
        "such as +14155551234. Optionally pass text to speak on the call."
    )
    args_schema: type[BaseModel] = PlivoMakeCallInput

    auth_id: str = ""
    auth_token: SecretStr = SecretStr("")
    from_number: str = ""
    answer_url: str = ""
    answer_method: str = "GET"

    _client: RestClient | None = PrivateAttr(default=None)

    def __init__(self, **kwargs: Any) -> None:
        """Resolve credentials and the Answer URL from arguments or the environment."""
        kwargs.setdefault("auth_id", os.getenv("PLIVO_AUTH_ID", ""))
        kwargs.setdefault("auth_token", os.getenv("PLIVO_AUTH_TOKEN", ""))
        kwargs.setdefault("from_number", os.getenv("PLIVO_FROM_NUMBER", ""))
        kwargs.setdefault("answer_url", os.getenv("PLIVO_ANSWER_URL", ""))
        kwargs.setdefault("answer_method", os.getenv("PLIVO_ANSWER_METHOD", "GET"))
        super().__init__(**kwargs)
        missing = [
            name
            for name, value in (
                ("PLIVO_AUTH_ID", self.auth_id),
                ("PLIVO_AUTH_TOKEN", self.auth_token.get_secret_value()),
                ("PLIVO_FROM_NUMBER", self.from_number),
                ("PLIVO_ANSWER_URL", self.answer_url),
            )
            if not value
        ]
        if missing:
            raise ValueError(
                f"Missing Plivo settings: {', '.join(missing)}. "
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

    def _answer_url_with_message(self, message: str | None) -> str:
        if not message:
            return self.answer_url
        parts = urlsplit(self.answer_url)
        query = dict(parse_qsl(parts.query))
        query["message"] = message
        return urlunsplit(
            (parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment)
        )

    def _run(
        self,
        to: str,
        message: str | None = None,
        run_manager: CallbackManagerForToolRun | None = None,
    ) -> str:
        """Place the call and return the Plivo request UUID."""
        client = self._get_client()
        try:
            response = client.calls.create(
                from_=self.from_number,
                to_=to,
                answer_url=self._answer_url_with_message(message),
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
