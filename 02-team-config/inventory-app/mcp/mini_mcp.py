"""A dependency-free MCP server over stdio (JSON-RPC 2.0, one message per line).

Just enough of the protocol for the exercises: tools and resources.
You don't need to understand this file for the exam (hosting MCP servers is
out of scope); it exists so the exercise runs without installing packages.
"""
import json
import sys


class MiniMCP:
    def __init__(self, name, version="0.1.0"):
        self.name, self.version = name, version
        self.tools, self.resources = {}, {}

    def tool(self, name, description, properties, required=()):
        def wrap(fn):
            self.tools[name] = {"fn": fn, "spec": {
                "name": name, "description": description,
                "inputSchema": {"type": "object", "properties": properties,
                                "required": list(required)}}}
            return fn
        return wrap

    def resource(self, uri, name, description, mime="application/json"):
        def wrap(fn):
            self.resources[uri] = {"fn": fn, "spec": {
                "uri": uri, "name": name, "description": description, "mimeType": mime}}
            return fn
        return wrap

    def _handle(self, msg):
        method, params = msg.get("method"), msg.get("params") or {}
        if method == "initialize":
            return {"protocolVersion": params.get("protocolVersion", "2025-06-18"),
                    "capabilities": {"tools": {}, "resources": {}},
                    "serverInfo": {"name": self.name, "version": self.version}}
        if method == "ping":
            return {}
        if method == "tools/list":
            return {"tools": [t["spec"] for t in self.tools.values()]}
        if method == "tools/call":
            t = self.tools.get(params.get("name"))
            if not t:
                raise KeyError(f"unknown tool {params.get('name')}")
            out = t["fn"](**(params.get("arguments") or {}))
            is_error = bool(isinstance(out, dict) and out.get("isError"))
            return {"content": [{"type": "text", "text": json.dumps(out)}], "isError": is_error}
        if method == "resources/list":
            return {"resources": [r["spec"] for r in self.resources.values()]}
        if method == "resources/read":
            r = self.resources.get(params.get("uri"))
            if not r:
                raise KeyError(f"unknown resource {params.get('uri')}")
            return {"contents": [{"uri": params["uri"], "mimeType": r["spec"]["mimeType"],
                                  "text": json.dumps(r["fn"](), indent=2)}]}
        raise NotImplementedError(method)

    def run(self):
        for line in sys.stdin:
            if not line.strip():
                continue
            msg = json.loads(line)
            if "id" not in msg:          # a notification: no reply
                continue
            try:
                reply = {"jsonrpc": "2.0", "id": msg["id"], "result": self._handle(msg)}
            except NotImplementedError as e:
                reply = {"jsonrpc": "2.0", "id": msg["id"],
                         "error": {"code": -32601, "message": f"Method not found: {e}"}}
            except Exception as e:  # noqa: BLE001
                reply = {"jsonrpc": "2.0", "id": msg["id"],
                         "error": {"code": -32603, "message": str(e)}}
            sys.stdout.write(json.dumps(reply) + "\n")
            sys.stdout.flush()
