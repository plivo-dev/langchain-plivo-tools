# langchain-plivo

This package connects [Plivo](https://www.plivo.com) to [LangChain](https://python.langchain.com), so agents can send SMS messages through Plivo as a tool.

## Installation

```bash
pip install langchain-plivo
```

## Setup

Set your Plivo credentials as environment variables, or pass them to the tool directly.

```bash
export PLIVO_AUTH_ID="your-auth-id"
export PLIVO_AUTH_TOKEN="your-auth-token"
export PLIVO_FROM_NUMBER="+14155551234"
```

You can find the Auth ID and Auth Token on the [Plivo console](https://cx.plivo.com) dashboard. The from number must be an SMS enabled Plivo phone number, in E.164 format.

## Usage

```python
from langchain_plivo import PlivoSendMessageTool

tool = PlivoSendMessageTool()

tool.invoke({"body": "Your order has shipped.", "to": "+14155551234"})
```

Credentials can also be passed in code instead of the environment.

```python
tool = PlivoSendMessageTool(
    auth_id="your-auth-id",
    auth_token="your-auth-token",
    from_number="+14155551234",
)
```

The tool returns the Plivo message UUID on success. Numbers use E.164 format.

## Placing a call

`PlivoMakeCallTool` places a phone call. The call is answered using an Answer URL that returns Plivo XML, so set `PLIVO_ANSWER_URL` in addition to the credentials above (or pass `answer_url` to the tool).

```python
from langchain_plivo import PlivoMakeCallTool

tool = PlivoMakeCallTool()

tool.invoke({"to": "+14155551234", "message": "Your monitor is down."})
```

When `message` is provided it is added to the Answer URL as a `message` query parameter, so the Answer XML can read it out. The tool returns the Plivo request UUID on success.

## Development

```bash
make install
make test
make lint
```

Integration tests place a real API call and run only when `PLIVO_AUTH_ID`, `PLIVO_AUTH_TOKEN`, `PLIVO_FROM_NUMBER` and `PLIVO_TO_NUMBER` are set.

```bash
make integration_test
```
