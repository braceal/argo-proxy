import json, urllib.request, time, uuid

URL = "http://localhost:44497/v1/chat/completions"

def call(tag, big):
    payload = {
        "model": "argo:claude-opus-4.8",
        "max_tokens": 16,
        # OpenAI format: system is a plain string message, NO cache_control possible
        "messages": [
            {"role": "system", "content": big},
            {"role": "user", "content": "Reply with: ok"},
        ],
    }
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(),
                                headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        body = json.loads(r.read().decode())
    u = body.get("usage", {})
    ptd = u.get("prompt_tokens_details", {}) or {}
    print(f"[{tag}] prompt_tokens={u.get('prompt_tokens')} cached_tokens={ptd.get('cached_tokens')} "
          f"full_usage={json.dumps(u)}")
    return u

# Large UNIQUE system prompt so it's a genuinely cold cache on the first call
uniq = str(uuid.uuid4())
big = (f"Reference document {uniq}. " + ("The quick brown fox jumps over the lazy dog. " * 800)).strip()

print("=== OpenAI chat-completions path (Hermes's format), NO client cache_control ===")
call("cold", big)
time.sleep(3)
call("warm", big)
