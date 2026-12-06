# Changelog

All notable changes to this project are documented here. This project follows
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## 0.3.0

This release breaks code that passes `message` to `PlivoMakeCall`. Pass `xml`
instead.

### Changed

- `PlivoMakeCall` takes an `xml` argument, the Plivo XML to run when the call
  is answered, in place of `message`. The `<Response>` root is optional.
- `PlivoMakeCall` no longer needs `PLIVO_ANSWER_URL`. By default it uses the
  Plivo-hosted Answer URL `https://www.plivo.com/api/answer-url` and passes the
  XML there, so there is nothing to host. Without `xml`, the call tool raises
  `ToolException`.
- `PlivoToolkit` builds the call tool from credentials alone, so it no longer
  leaves it out for a missing Answer URL.
- A missing credential raises `Missing Plivo credentials` from both tools.
- With `PLIVO_ANSWER_URL` or `answer_url` set, `xml` reaches your endpoint as an
  `xml` query parameter. The `message` query parameter is no longer sent.

## 0.2.0

### Changed

- Renamed `PlivoSendMessageTool` to `PlivoSendMessage` and `PlivoMakeCallTool` to
  `PlivoMakeCall`, matching the naming used across LangChain tool packages. The former
  names still import and resolve to the renamed classes, raising a `DeprecationWarning`,
  and are scheduled for removal in 0.3.0.
- Rewrote the package summary and README opening to state what the tools do rather than
  what the package is.

### Added

- `PlivoToolkit`, which returns every tool the current configuration supports. A tool
  whose configuration is incomplete is omitted with a warning naming the missing setting,
  so an account using SMS alone does not need an Answer URL to build the toolkit. An
  error is raised only when no tool at all could be built.
- `Requirements`, `Security`, and `Limitations` sections in the README, covering the
  absence of a destination allowlist and the escaping an Answer URL endpoint has to apply
  to the `message` parameter.
- A changelog.

### Unchanged

- The tool names the model matches on, `plivo_send_message` and `plivo_make_call`, so
  agent behaviour does not shift on upgrade.

## 0.1.0

### Added

- `PlivoSendMessageTool`, sending an SMS through Plivo and returning the message UUID.
- `PlivoMakeCallTool`, placing a voice call through Plivo and returning the request UUID,
  with an optional `message` argument appended to the Answer URL as a query parameter.
- Credentials resolved from constructor arguments first, then the environment, with the
  Auth Token held as a `SecretStr`.
