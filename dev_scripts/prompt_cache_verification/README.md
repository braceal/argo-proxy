# Anthropic prompt-cache breakpoint verification

These scripts validate the `_inject_anthropic_cache_breakpoints()` patch in
`src/argoproxy/endpoints/dispatch.py`.

## Background

Anthropic prompt caching requires explicit `cache_control` breakpoints on
content blocks. Clients that speak **OpenAI chat-completions** or Google formats
have no way to express these breakpoints, so a naive OpenAI→Anthropic conversion
sends every turn with a cold cache and pays full input-token price.

This patch auto-injects up to Anthropic's 4-breakpoint maximum in
`_build_pipeline()` whenever `target_provider == "anthropic"`:

1. last tool definition        → caches all tool schemas
2. end of the system block     → caches tools + system prefix
3. last user message           → caches the conversation so far
4. second-to-last user message → keeps a rolling prefix cache warm

Any client-supplied breakpoints are respected (the injector becomes a no-op).

## Scripts

- `test_inject.py` — offline unit tests for the injector (placement,
  idempotency, respecting client breakpoints, string normalization). Loads the
  helper functions directly from `dispatch.py` without importing the full
  package, so it runs without network access.
- `cache_test3.py` — native `/v1/messages` probe proving the upstream honors
  `cache_control` (cold writes cache, warm reads it).
- `cache_test_openai.py` — non-streaming `/v1/chat/completions` (the format
  Hermes/OpenAI-style clients use). Verifies `cached_tokens > 0` on the warm call.
- `cache_test_stream.py` — streaming `/v1/chat/completions`. Same verification
  over SSE with `stream_options.include_usage`.

## Running

The `cache_test_*.py` scripts hit a running argo-proxy at
`http://localhost:44497`. Adjust the URL/model as needed.

```bash
python3 test_inject.py            # offline, no proxy needed
python3 cache_test_openai.py      # requires running proxy
python3 cache_test_stream.py      # requires running proxy
```

## Observed results (Claude Opus 4.8 via ANL Argo)

| Path                        | cold cached_tokens | warm cached_tokens |
|-----------------------------|--------------------|--------------------|
| OpenAI non-streaming        | 0                  | 14,442             |
| OpenAI streaming            | 0                  | 28,888             |
