# Groq Chat Completions reference

Owner: @meiyang_microsoft  
Last verified: 2026-12-04

The Groq Chat Completions API accepts `POST https://api.groq.com/openai/v1/chat/completions` with a bearer API key and a JSON object containing `model` and `messages`. When no tools are supplied, `tool_choice` defaults to `none`. `openai/gpt-oss-20b` supports `low`, `medium`, and `high` reasoning; `low` is the least of these. This model supports hosted browser and code tools when they are supplied in `tools`; omit them. Non-streaming output has a `choices` array with assistant message content. HTTP 429 signals rate limiting. The documented example reports `usage.prompt_tokens`, `completion_tokens`, and `total_tokens`; optional detailed usage must not be assumed present.

Groq's public model page lists prices; free-plan model availability and organization limits are account-specific and can change. Confirm the plan and quota in the user's account before a live test. Do not assume a listed model is free or enable paid usage automatically.

Sources: [API reference](https://console.groq.com/docs/api-reference), [model details](https://console.groq.com/docs/model/openai/gpt-oss-20b), [browser search](https://console.groq.com/docs/browser-search), [code execution](https://console.groq.com/docs/code-execution), [rate limits](https://console.groq.com/docs/rate-limits).
