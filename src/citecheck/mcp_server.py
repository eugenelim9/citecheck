"""Minimal MCP stdio server for verify_citations (JSON-RPC 2.0)."""
import json
import sys
from . import verify_citations

TOOL = {"name":"verify_citations", "description":"Fetch cited URLs and check optional excerpts; this does not assess claim truth.", "inputSchema":{"type":"object","properties":{"citations":{"type":"array","items":{"type":"object","properties":{"url":{"type":"string"},"excerpt":{"type":"string"}},"required":["url"]}}},"required":["citations"]}}

def _version():
    try:
        from importlib.metadata import version
        return version("astropunch-citecheck")
    except Exception:
        return "unknown"

class InvalidParams(ValueError):
    """Invalid tool arguments supplied by the JSON-RPC caller."""

def dispatch(message):
    method = message.get("method")
    if method == "initialize": return {"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"citecheck","version":_version()}}
    if method == "tools/list": return {"tools":[TOOL]}
    if method == "tools/call" and message.get("params", {}).get("name") == "verify_citations":
        citations = message["params"].get("arguments", {}).get("citations")
        if not isinstance(citations, list) or any(not isinstance(item, dict) for item in citations):
            raise InvalidParams("citations must be an array of objects")
        result = verify_citations(citations)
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
            if "id" in locals().get("msg", {}): print(json.dumps({"jsonrpc":"2.0","id":msg["id"],"error":{"code":-32602 if isinstance(e, InvalidParams) else -32603,"message":str(e)}}), flush=True)
if __name__ == "__main__": main()
