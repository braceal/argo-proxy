import json, urllib.request, time, uuid

URL = "http://localhost:44497/v1/messages"

def call(tag, model, big, beta=False, unique=""):
    payload = {
        "model": model,
        "max_tokens": 16,
        "system": [{"type": "text", "text": big + unique, "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": "Reply with: ok"}],
    }
    h = {"Content-Type": "application/json", "anthropic-version": "2023-06-01"}
    if beta:
        h["anthropic-beta"] = "prompt-caching-2024-07-31"
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers=h)
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            body = json.loads(r.read().decode())
        u = body.get("usage", {})
        print(f"[{tag}] in={u.get('input_tokens')} cc={u.get('cache_creation_input_tokens')} cr={u.get('cache_read_input_tokens')}")
        return u
    except urllib.error.HTTPError as e:
        print(f"[{tag}] HTTP {e.code}: {e.read().decode()[:300]}")
    except Exception as e:
        print(f"[{tag}] ERR {type(e).__name__}: {e}")

# Very large, UNIQUE prompt so it definitely exceeds min-cache and isn't a stale/foreign cache
uniq = str(uuid.uuid4())
big = (f"Reference doc {uniq}. " + ("The quick brown fox jumps over the lazy dog. " * 800)).strip()

print("=== OPUS (min 1024 tok), no beta header ===")
call("opus-cold", "argo:claude-opus-4.8", big, beta=False)
time.sleep(3)
call("opus-warm", "argo:claude-opus-4.8", big, beta=False)

print("=== OPUS, WITH prompt-caching beta header ===")
big2 = (f"Reference doc {uuid.uuid4()}. " + ("The quick brown fox jumps over the lazy dog. " * 800)).strip()
call("opusB-cold", "argo:claude-opus-4.8", big2, beta=True)
time.sleep(3)
call("opusB-warm", "argo:claude-opus-4.8", big2, beta=True)
