import json, urllib.request, time, uuid

URL = "http://localhost:44497/v1/chat/completions"

def call(tag, big):
    payload = {
        "model": "argo:claude-opus-4.8",
        "max_tokens": 16,
        "stream": True,
        "stream_options": {"include_usage": True},
        "messages": [
            {"role": "system", "content": big},
            {"role": "user", "content": "Reply with: ok"},
        ],
    }
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(),
                                headers={"Content-Type": "application/json"})
    usage = None
    with urllib.request.urlopen(req, timeout=90) as r:
        for raw in r:
            line = raw.decode().strip()
            if line.startswith("data:"):
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    obj = json.loads(data)
                except Exception:
                    continue
                if obj.get("usage"):
                    usage = obj["usage"]
    ptd = (usage or {}).get("prompt_tokens_details", {}) or {}
    print(f"[{tag}] stream usage={json.dumps(usage)} cached_tokens={ptd.get('cached_tokens')}")
    return usage

uniq = str(uuid.uuid4())
big = (f"Streaming ref {uniq}. " + ("The quick brown fox jumps over the lazy dog. " * 800)).strip()

print("=== STREAMING OpenAI chat-completions (Hermes's real path) ===")
call("cold", big)
time.sleep(3)
call("warm", big)
