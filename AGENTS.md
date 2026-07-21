# AGENTS.md

Integration-specific context for the `langchain-plivo-tools` package.

## What this is

A LangChain integration that exposes Plivo as agent tools. It ships two tools
in `langchain_plivo_tools/tools.py`.

- `PlivoSendMessageTool` sends an SMS through Plivo and returns the message UUID.
- `PlivoMakeCallTool` places a voice call through Plivo and returns the request UUID.

The import package is `langchain_plivo_tools` and the PyPI distribution name is
`langchain-plivo-tools`. These must stay aligned.

## The Answer URL requirement for calls

Plivo does not speak text directly. When a call connects, Plivo fetches an
Answer URL that must return Plivo XML. The caller has to host that endpoint.
`PlivoMakeCallTool` appends the optional `message` argument to the Answer URL as
a `message` query parameter, so the endpoint reads it and returns XML such as
`<Response><Speak>{message}</Speak></Response>`. The Answer URL is fetched with
the method in `answer_method` (default `GET`, because the text rides in the
query string), overridable to `POST`.

## Credentials and environment variables

Resolved from constructor arguments first, then the environment.

- `PLIVO_AUTH_ID` and `PLIVO_AUTH_TOKEN` are the account credentials.
- `PLIVO_FROM_NUMBER` is the Plivo number to send or call from, in E.164 format.
- `PLIVO_ANSWER_URL` is required only for calls.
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
