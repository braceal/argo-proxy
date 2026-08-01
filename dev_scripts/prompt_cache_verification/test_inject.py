import json, types

# Load only the target functions from dispatch.py without importing the package
# (avoids heavy deps). We exec the function source in an isolated namespace.
src_path = "/home/abrace/.local/share/uv/tools/argo-proxy/lib/python3.12/site-packages/argoproxy/endpoints/dispatch.py"
src = open(src_path).read()

# Extract the block of helper functions we added by slicing on known markers.
start = src.index("def _has_cache_control(")
end = src.index("_STREAMING_HEADERS")
block = src[start:end]

ns = {"Any": object}
exec(compile(block, src_path, "exec"), ns)
_inject = ns["_inject_anthropic_cache_breakpoints"]

body = {
    "model": "claudeopus48",
    "system": [{"type": "text", "text": "You are a helpful agent. " * 500}],
    "tools": [{"name": f"tool{i}", "description": "d", "input_schema": {}} for i in range(31)],
    "messages": [
        {"role": "user", "content": "first question"},
        {"role": "assistant", "content": [{"type": "text", "text": "ans"}]},
        {"role": "user", "content": [{"type": "tool_result", "content": "x"}]},
        {"role": "user", "content": "latest question"},
    ],
    "max_tokens": 100,
}
_inject(body)

def locate(b):
    out = []
    for i, t in enumerate(b.get("tools", []) or []):
        if "cache_control" in t: out.append(f"tools[{i}]")
    s = b.get("system")
    if isinstance(s, list):
        for i, blk in enumerate(s):
            if "cache_control" in blk: out.append(f"system[{i}]")
    for i, m in enumerate(b.get("messages", [])):
        c = m.get("content")
        if isinstance(c, list):
            for j, blk in enumerate(c):
                if isinstance(blk, dict) and "cache_control" in blk:
                    out.append(f"msg[{i}].content[{j}] role={m['role']}")
    return out

bps = locate(body)
print("breakpoints placed:", len(bps))
for b in bps: print("  ", b)
assert len(bps) == 4, f"expected 4, got {len(bps)}"

before = json.dumps(body)
_inject(body)
assert json.dumps(body) == before, "not idempotent"
print("idempotent: OK")

body2 = {"system": [{"type": "text", "text": "x", "cache_control": {"type": "ephemeral"}}],
         "messages": [{"role": "user", "content": "hi"}]}
b2 = json.dumps(body2); _inject(body2)
assert json.dumps(body2) == b2, "did not respect client bp"
print("respects client breakpoints: OK")

body3 = {"system": "sys string", "messages": [{"role": "user", "content": "q"}]}
_inject(body3)
assert isinstance(body3["system"], list) and "cache_control" in body3["system"][0]
assert isinstance(body3["messages"][0]["content"], list)
print("string normalization: OK")

# no tools, no system, single user
body4 = {"messages": [{"role": "user", "content": "only"}]}
_inject(body4)
print("minimal body bps:", locate(body4))

print("\nALL ASSERTIONS PASSED")
