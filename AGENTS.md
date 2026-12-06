# AGENTS.md

Integration-specific context for the `langchain-plivo-tools` package.

## What this is

A LangChain integration that exposes Plivo as agent tools. Everything lives in
`langchain_plivo_tools/tools.py`.

- `PlivoSendMessage` sends an SMS through Plivo and returns the message UUID.
- `PlivoMakeCall` places a voice call through Plivo and returns the request UUID.
- `PlivoToolkit` returns whichever of those the configuration supports.

The import package is `langchain_plivo_tools` and the PyPI distribution name is
`langchain-plivo-tools`. These must stay aligned.

## Two naming layers, only one of which was renamed

0.2.0 renamed the classes off a `Tool` suffix, matching `DiscordSendMessage` and
`TavilySearch` upstream. The 0.1.0 names still resolve through a module-level
`__getattr__` in `__init__.py`, which warns and is scheduled for removal in
0.3.0. Keeping them out of `__all__` is deliberate.

The `name` attribute on each tool, `plivo_send_message` and `plivo_make_call`,
is a separate namespace and was **not** renamed. That string is what the model
matches on when selecting a tool, so editing it changes agent behaviour on
upgrade. Leave it alone.

## The toolkit omits rather than raises

`get_tools` catches `ValueError` per tool, warns naming the missing setting, and
raises only when no tool at all could be built.
A toolkit field left as `None` is omitted from the forwarded kwargs, because an
empty string reads as a real value to a tool constructor and would suppress its
environment fallback.

## The Answer URL for calls

Plivo does not speak text directly. When a call connects, Plivo fetches an
Answer URL that must return Plivo XML. By default `PlivoMakeCall` uses
`DEFAULT_ANSWER_URL` (`https://www.plivo.com/api/answer-url`), which Plivo hosts
and which returns the XML in its `xml` query parameter. The tool passes its
`xml` argument there unchanged, with or without the `<Response>` root, so the
caller hosts nothing. The tool does not build or escape XML. With the default URL
a call without `xml`, or with `xml` over 8,000 characters, raises `ToolException`
before any API call.

When `PLIVO_ANSWER_URL` or `answer_url` is set, the tool appends `xml`, when
given, to that URL as an `xml` query parameter instead, and the endpoint returns
its own XML. The Answer URL is fetched with the method in `answer_method` (default
`GET`), overridable to `POST`.

## Credentials and environment variables

Resolved from constructor arguments first, then the environment.

- `PLIVO_AUTH_ID` and `PLIVO_AUTH_TOKEN` are the account credentials.
- `PLIVO_FROM_NUMBER` is the Plivo number to send or call from, in E.164 format.
- `PLIVO_ANSWER_URL` optionally replaces the hosted Answer URL for calls.
- `PLIVO_ANSWER_METHOD` optionally overrides the call answer method (default `GET`).
- `PLIVO_TO_NUMBER` is used only by the live integration tests.

Missing credentials raise a `ValueError` at construction time. Failures during a
tool run (a Plivo SDK error, or a missing UUID in the response) raise a
`ToolException` so agents receive a recoverable error rather than a raw traceback.

## Running tests and building

This repo uses `uv`.

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy langchain_plivo_tools
uv run pytest tests/unit_tests
uv build
```

Unit tests monkeypatch `plivo.RestClient` and never hit the network. Integration
tests under `tests/integration_tests` place real, billed API calls and are
skipped unless the relevant environment variables are set.

## Publishing

The publish target is PyPI, under the Plivo organization account. Do not publish
from a local machine without approval.
