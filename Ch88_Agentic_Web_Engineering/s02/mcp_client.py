# A minimal MCP client: starts the server as a subprocess and speaks
# JSON-RPC 2.0 over its stdin and stdout.
import itertools
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


class McpClient:
    def __init__(self):
        self.proc = subprocess.Popen(
            [sys.executable, os.path.join(HERE, "mcp_server.py")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            cwd=HERE)
        self.ids = itertools.count(1)

    def rpc(self, method, params=None):
        msg = {"jsonrpc": "2.0", "id": next(self.ids), "method": method,
               "params": params or {}}
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def start(self):
        init = self.rpc("initialize", {"protocolVersion": "2025-06-18",
                                       "capabilities": {},
                                       "clientInfo": {"name": "watch"}})
        self.proc.stdin.write(json.dumps(
            {"jsonrpc": "2.0", "method": "notifications/initialized"})
            + "\n")
        self.proc.stdin.flush()
        return init["result"]

    def call(self, name, **args):
        r = self.rpc("tools/call", {"name": name, "arguments": args})
        res = r["result"]
        if res["isError"]:
            raise RuntimeError(res["content"][0]["text"])
        return res["structuredContent"]

    def close(self):
        self.proc.stdin.close(); self.proc.wait(timeout=5)
