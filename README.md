# Automatio web search and page reading for Hermes Agent

A web backend for [Hermes Agent](https://github.com/NousResearch/hermes-agent): `web_search` and `web_extract` through the [Automatio](https://automatio.ai) API.

## Install

```bash
hermes plugins install automatio-co/hermes-web-automatio
hermes plugins enable web-automatio
```

Make a key at https://automatio.ai/integrations?tab=api-keys and set `AUTOMATIO_API_KEY`. Then choose the backend:

```yaml
web:
  search_backend: automatio
  extract_backend: automatio
```

Now ask Hermes something that needs the web, for example "Search for the latest release notes of SQLite and read the first page".

## What is sent and what it costs

- Search queries and every address given to `web_extract` are sent to `automatio.ai` with your key.
- Calls are paid in Automatio credits from that key's account. A new account has 1,000 free credits, no card. Paid plans start at $18 a month.
- No other network calls, no telemetry, nothing stored.

Support: support@automatio.ai. License: MIT.
