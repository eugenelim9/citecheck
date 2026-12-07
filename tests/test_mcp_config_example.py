import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class TestMCPClientConfigExample(unittest.TestCase):
    def test_example_shape_and_handshake(self):
        cfg = json.loads((ROOT / "examples" / "mcp-client-config.json").read_text())
        server = cfg["mcpServers"]["citecheck"]
        self.assertEqual(server["command"], "citecheck-mcp")
        self.assertIsInstance(server["args"], list)
        # citecheck-mcp is console-script sugar for this module; run the same entry point.
        env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
        reqs = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2024-11-05", "capabilities": {},
                "clientInfo": {"name": "test", "version": "0"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        ]
        out = subprocess.run([sys.executable, "-m", "citecheck.mcp_server"], env=env, timeout=30,
                             input="\n".join(json.dumps(r) for r in reqs) + "\n",
                             capture_output=True, text=True).stdout
        replies = {r["id"]: r for r in map(json.loads, out.splitlines()) if "id" in r}
        self.assertEqual(replies[1]["result"]["serverInfo"]["name"], "citecheck")
        self.assertIn("verify_citations", [t["name"] for t in replies[2]["result"]["tools"]])


if __name__ == "__main__":
    unittest.main()
