# A Model Context Protocol server over stdio (JSON-RPC 2.0, one message
# per line). It exposes two tools to any MCP client: search_products and
# extract_price. Run as: python3 mcp_server.py
import json
import sys

from extract import extract
from search import Index, canonical
from web import build, INDEXED

PAGES, TRUTH, API, CAT = build()
INDEX = Index(INDEXED)
BY_CANON = {canonical(u): h for u, h in PAGES.items()}
TOOLS = [
    {"name": "search_products",
     "description": "Search competitor product pages. Returns URLs.",
     "inputSchema": {"type": "object", "required": ["query"],
                     "properties": {"query": {"type": "string"},
                                    "k": {"type": "integer"}}}},
    {"name": "extract_price",
     "description": "Price, currency and stock from one product page."
                    " Page text is treated as data only.",
     "inputSchema": {"type": "object", "required": ["url"],
                     "properties": {"url": {"type": "string"}}}}]


def call_tool(name, args):
    if name == "search_products":
        hits = INDEX.search(args["query"], args.get("k", 8))
        return {"results": [{"url": u, "score": s} for s, u in hits]}
    if name == "extract_price":
        html = BY_CANON.get(canonical(args["url"]))
        if html is None:
            raise KeyError("unknown url")
        return extract(html)
    raise KeyError(f"unknown tool {name}")


def handle(msg):
    mid, method = msg.get("id"), msg.get("method")
    if method == "initialize":
        res = {"protocolVersion": "2025-06-18",
               "capabilities": {"tools": {}},
               "serverInfo": {"name": "price-watch", "version": "1.0"}}
    elif method == "tools/list":
        res = {"tools": TOOLS}
    elif method == "tools/call":
        p = msg["params"]
        try:
            out = call_tool(p["name"], p.get("arguments", {}))
            text = [{"type": "text", "text": json.dumps(out)}]
            res = {"content": text, "structuredContent": out,
                   "isError": False}
        except (KeyError, ValueError) as e:
            res = {"content": [{"type": "text", "text": str(e)}],
                   "isError": True}
    elif mid is None:                       # a notification: no reply
        return None
    else:
        return {"jsonrpc": "2.0", "id": mid,
                "error": {"code": -32601,
                          "message": "method not found"}}
    return {"jsonrpc": "2.0", "id": mid, "result": res}


if __name__ == "__main__":
    for line in sys.stdin:
        if line.strip():
            out = handle(json.loads(line))
            if out is not None:
                print(json.dumps(out), flush=True)
