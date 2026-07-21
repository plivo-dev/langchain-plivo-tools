# langchain-plivo-tools

This package connects [Plivo](https://www.plivo.com) to [LangChain](https://python.langchain.com), so agents can send SMS messages and place voice calls through Plivo as tools.

## Installation

```bash
pip install langchain-plivo-tools
```

## Setup

Set your Plivo credentials as environment variables, or pass them to the tool directly.

```bash
export PLIVO_AUTH_ID="your-auth-id"
export PLIVO_AUTH_TOKEN="your-auth-token"
export PLIVO_FROM_NUMBER="+14155551234"
```

You can find the Auth ID and Auth Token on the [Plivo console](https://cx.plivo.com/?utm_source=github&utm_medium=oss&utm_campaign=langchain-plivo-tools) dashboard. The from number must be a Plivo phone number in E.164 format that is enabled for the service you are using (SMS or voice).

## Send an SMS

```python
from langchain_plivo_tools import PlivoSendMessageTool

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

## Make a call

`PlivoMakeCallTool` places a phone call. Plivo answers the call by fetching an **Answer URL** that returns Plivo XML, so you must host an endpoint that returns that XML and set `PLIVO_ANSWER_URL` in addition to the credentials above (or pass `answer_url` to the tool).

```python
from langchain_plivo_tools import PlivoMakeCallTool

tool = PlivoMakeCallTool()

tool.invoke({"to": "+14155551234", "message": "Your monitor is down."})
```

### The Answer URL contract

When the call connects, Plivo fetches your Answer URL and expects a Plivo XML document in response. By default the URL is fetched with **GET**, because the optional `message` you pass is appended to the Answer URL as a `message` query parameter. Your endpoint reads that parameter and returns XML that speaks it. A minimal response looks like this.

```xml
<Response><Speak>{message}</Speak></Response>
```

For example, if you invoke the tool with `message="Your monitor is down."`, Plivo requests your Answer URL with `?message=Your+monitor+is+down.` and your endpoint should return:

```xml
<Response><Speak>Your monitor is down.</Speak></Response>
```

If you prefer your endpoint to receive the parameters as a POST body, set the answer method to `POST`, either through the environment or on the tool.

```bash
export PLIVO_ANSWER_METHOD="POST"
```

```python
tool = PlivoMakeCallTool(answer_method="POST")
```

The tool returns the Plivo request UUID on success.

## Using the tools with a LangChain agent

Both tools are standard LangChain tools, so you can bind them to a chat model or hand them to an agent.

```python
from langchain.chat_models import init_chat_model
from langgraph.prebuilt import create_react_agent

from langchain_plivo_tools import PlivoMakeCallTool, PlivoSendMessageTool

tools = [PlivoSendMessageTool(), PlivoMakeCallTool()]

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

## Development

```bash
make install
make test
make lint
```

Integration tests place a real API call and run only when `PLIVO_AUTH_ID`, `PLIVO_AUTH_TOKEN`, `PLIVO_FROM_NUMBER` and `PLIVO_TO_NUMBER` are set (calls also need `PLIVO_ANSWER_URL`).

```bash
make integration_test
```
