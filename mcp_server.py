"""Minimal MCP stdio server for verify_citations (JSON-RPC 2.0)."""
import json
import sys
from . import verify_citations

TOOL = {"name":"verify_citations", "description":"Fetch cited URLs and check optional excerpts; this does not assess claim truth.", "inputSchema":{"type":"object","properties":{"citations":{"type":"array","items":{"type":"object","properties":{"url":{"type":"string"},"excerpt":{"type":"string"}},"required":["url"]}}},"required":["citations"]}}
def dispatch(message):
    method = message.get("method")
    if method == "initialize": return {"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"citecheck","version":"0.1.0"}}
    if method == "tools/list": return {"tools":[TOOL]}
    if method == "tools/call" and message.get("params", {}).get("name") == "verify_citations":
        result = verify_citations(message["params"]["arguments"]["citations"])
        return {"content":[{"type":"text","text":json.dumps(result)}],"structuredContent":result}
    if method == "notifications/initialized": return None
    raise ValueError("method not supported")
def main():
    for line in sys.stdin:
        try:
            msg=json.loads(line); result=dispatch(msg)
            if "id" in msg and result is not None:
                print(json.dumps({"jsonrpc":"2.0","id":msg["id"],"result":result}), flush=True)
        except Exception as e:
            if "id" in locals().get("msg", {}): print(json.dumps({"jsonrpc":"2.0","id":msg["id"],"error":{"code":-32603,"message":str(e)}}), flush=True)
if __name__ == "__main__": main()
