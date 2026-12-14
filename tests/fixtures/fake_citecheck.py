import json, sys
if "boom" in sys.argv[-1]:
    print("bad", file=sys.stderr); raise SystemExit(2)
v = "unsupported" if "fail" in sys.argv[-1] else "supported"
print(json.dumps({"citations": [{"url": "https://example.org/a", "verdict": v, "error": None}]}))
