# langchain-plivo-tools

[![PyPI version](https://img.shields.io/pypi/v/langchain-plivo-tools.svg)](https://pypi.org/project/langchain-plivo-tools/)
[![Python versions](https://img.shields.io/pypi/pyversions/langchain-plivo-tools.svg)](https://pypi.org/project/langchain-plivo-tools/)
[![License MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![CI](https://github.com/plivo-dev/langchain-plivo-tools/actions/workflows/ci.yml/badge.svg)](https://github.com/plivo-dev/langchain-plivo-tools/actions/workflows/ci.yml)

Plivo SMS and voice tools for [LangChain](https://python.langchain.com) agents. An agent
sends text messages and places phone calls through
[Plivo](https://cx.plivo.com/?utm_source=github&utm_medium=oss&utm_campaign=langchain-plivo-tools).

| Capability | Detail |
|---|---|
| Send SMS | An agent sends a text message and receives the Plivo message UUID |
| Place calls | An agent dials a number and runs the Plivo XML it passes when the call connects |
| Toolkit | `PlivoToolkit` returns every tool the current configuration supports |
| Credentials | Read from the environment or passed to the constructor, held as `SecretStr` |

## Requirements

| Requirement | Detail |
|---|---|
| Python | 3.10 or later |
| Plivo account | Auth ID and Auth Token from the [Plivo console](https://cx.plivo.com/?utm_source=github&utm_medium=oss&utm_campaign=langchain-plivo-tools) |
| Plivo number | In E.164 format, enabled for SMS, voice, or both |

## Installation

```bash
pip install langchain-plivo-tools
```

### Upgrading from 0.1.0

The two tool classes lost their `Tool` suffix in 0.2.0 to match the naming used
across LangChain tool packages.

| 0.1.0 | 0.2.0 |
| --- | --- |
| `PlivoSendMessageTool` | `PlivoSendMessage` |
| `PlivoMakeCallTool` | `PlivoMakeCall` |

The old names still import and resolve to the renamed classes, raising a
`DeprecationWarning`. They are scheduled for removal in 0.3.0. The tool names
the model sees, `plivo_send_message` and `plivo_make_call`, are unchanged, so
agent behaviour does not shift on upgrade.

## Setup

Set the Plivo credentials as environment variables, or pass them to the tool directly.

```bash
export PLIVO_AUTH_ID="your-auth-id"
export PLIVO_AUTH_TOKEN="your-auth-token"
export PLIVO_FROM_NUMBER="+14155551234"
```

The Auth ID and Auth Token are on the [Plivo console](https://cx.plivo.com/?utm_source=github&utm_medium=oss&utm_campaign=langchain-plivo-tools) dashboard. The from number must be a Plivo phone number in E.164 format, enabled for SMS, voice, or both.

## Send an SMS

```python
from langchain_plivo_tools import PlivoSendMessage

tool = PlivoSendMessage()

tool.invoke({"body": "Your order has shipped.", "to": "+14155551234"})
```

Credentials can also be passed in code instead of the environment.

```python
tool = PlivoSendMessage(
    auth_id="your-auth-id",
    auth_token="your-auth-token",
    from_number="+14155551234",
)
```

The tool returns the Plivo message UUID on success. Numbers use E.164 format.

## Make a call

`PlivoMakeCall` places a phone call that runs the Plivo XML in the `xml` argument when it is answered. It needs only the credentials above.

```python
from langchain_plivo_tools import PlivoMakeCall

tool = PlivoMakeCall()

tool.invoke({"to": "+14155551234", "xml": "<Speak>Your monitor is down.</Speak>"})
```

### How the call is answered

When a call connects, Plivo fetches an **Answer URL** and runs the Plivo XML it returns. By default the tool uses `https://www.plivo.com/api/answer-url`, which Plivo hosts and which returns the XML passed in its `xml` query parameter. The tool passes the `xml` argument unchanged. The `<Response>` root is optional, because the hosted URL adds it when it is missing. Any Plivo XML works, for example a message followed by a transfer:

```xml
<Speak>Connecting you to support.</Speak><Dial><Number>+14155550100</Number></Dial>
```

The hosted URL rejects XML that is not well formed or uses elements Plivo does not support, and the call then fails.

### Use your own Answer URL

To use your own endpoint, set `PLIVO_ANSWER_URL` or pass `answer_url`. When the `xml` argument is given, the tool adds it to that URL as an `xml` query parameter, which your endpoint can use or ignore. Your endpoint is fetched with **GET** by default. To fetch it with POST, set the answer method to `POST`, either through the environment or on the tool.

```bash
export PLIVO_ANSWER_METHOD="POST"
```

```python
tool = PlivoMakeCall(answer_method="POST")
```

The tool returns the Plivo request UUID on success.

## Configuration

Every setting reads from an environment variable, and any of them can be overridden by passing the matching argument to the tool constructor.

| Environment variable | Constructor argument | Used by | Purpose |
| --- | --- | --- | --- |
| `PLIVO_AUTH_ID` | `auth_id` | both tools | Plivo account Auth ID |
| `PLIVO_AUTH_TOKEN` | `auth_token` | both tools | Plivo account Auth Token |
| `PLIVO_FROM_NUMBER` | `from_number` | both tools | Plivo number that sends the SMS or places the call |
| `PLIVO_ANSWER_URL` | `answer_url` | `PlivoMakeCall` | Optional. Your own endpoint that returns Plivo XML when the call connects. Defaults to the Plivo-hosted Answer URL |
| `PLIVO_ANSWER_METHOD` | `answer_method` | `PlivoMakeCall` | HTTP method Plivo uses to fetch the Answer URL, defaults to `GET` |

## Using the tools with a LangChain agent

Both tools are standard LangChain tools, so they can be bound to a chat model or handed to an agent.

```python
from langchain.chat_models import init_chat_model
from langgraph.prebuilt import create_react_agent

from langchain_plivo_tools import PlivoMakeCall, PlivoSendMessage

tools = [PlivoSendMessage(), PlivoMakeCall()]

model = init_chat_model("claude-sonnet-4-5-20250929", model_provider="anthropic")
agent = create_react_agent(model, tools)

result = agent.invoke(
    {
        "messages": [
            {
                "role": "user",
                "content": "Text +14155551234 to let them know their order shipped.",
            }
        ]
    }
)
print(result["messages"][-1].content)
```

### Every tool at once with the toolkit

`PlivoToolkit` hands an agent all of the Plivo tools in one call, which keeps the
agent setup unchanged as more tools are added to the package.

```python
from langchain_plivo_tools import PlivoToolkit

agent = create_react_agent(model, PlivoToolkit().get_tools())
```

The toolkit reads the same environment variables as the individual tools, and any
argument passed to it is forwarded to every tool that accepts one.

```python
toolkit = PlivoToolkit(
    auth_id="your-auth-id",
    auth_token="your-auth-token",
    from_number="+14155551234",
)
```

A tool whose configuration is incomplete is left out of the returned list rather
than raising, with a warning naming the missing setting, so a tool absent from an
agent stays traceable. Nothing being configurable is an error.

## Security

- The Auth Token is held as a `SecretStr`, keeping it out of `repr()` and log output
- Credentials are read from the environment or passed to the constructor, and this package
  writes neither to disk
- Both tools perform billable actions against a number the model supplies. No destination
  allowlist or rate limit is applied here, so those controls belong in the host application
  or in Plivo spend limits
- The call runs whatever Plivo XML the model passes, including `<Dial>` to another number.
  The hosted Answer URL checks that the XML is valid, not what it does. Restrict the XML in
  the host application, or use your own Answer URL, if the model should not choose the call
  flow. With your own Answer URL, the `xml` query parameter is untrusted input

## Limitations

- SMS only. MMS and WhatsApp are not covered
- Number lookup and Verify are not included
- With the default Answer URL, a call needs `xml`, limited to 8,000 characters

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

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.
