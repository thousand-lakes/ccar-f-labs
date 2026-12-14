"""Team MCP servers for Exercise 4: a searchable research archive.

Started twice by .mcp.json, as two servers, so each subagent can be given one whole server:
  archive-search  (python3 mcp/archive_server.py search)  -> search_archive(query): metadata only
  archive-docs    (python3 mcp/archive_server.py docs)    -> fetch_document(doc_id): full text

Simulated outage: any query about the economy, retail, spending or business
times out (transient error). That's your error-propagation test.
"""
import re
import sys
from pathlib import Path
from mini_mcp import MiniMCP

ARCHIVE = Path(__file__).resolve().parent.parent / "archive"
MODE = sys.argv[1] if len(sys.argv) > 1 else "search"
mcp = MiniMCP(f"archive-{MODE}")
OUTAGE = re.compile(r"econom|retail|spend|business|footfall|shop", re.I)


def _docs():
    out = {}
    for f in sorted(ARCHIVE.glob("*.md")):
        head, body = f.read_text().split("---", 2)[1:]
        meta = dict(line.split(": ", 1) for line in head.strip().splitlines())
        out[meta["id"]] = {"meta": meta, "body": body.strip()}
    return out


SEARCH_DESC = ("Search the Port Meridian research archive by keywords. Returns metadata only "
               "(id, title, publisher, url, published, data_collected, topics) for each match. "
               "Documents are read with fetch_document (a different server). An empty list "
               "means no matches, not a failure.")
FETCH_DESC = ("Full text of ONE archive document by its id (e.g. TD-2025-03), with its metadata. "
              "Use after search results give you an id. Unknown id -> validation error.")


def search_archive(query):
    if OUTAGE.search(query):
        return {"isError": True, "errorCategory": "transient", "isRetryable": True,
                "message": "Archive search timed out after 30s (economic data index unavailable).",
                "attempted_query": query}
    words = [w for w in re.findall(r"[a-z]+", query.lower()) if len(w) > 2]
    hits = [d["meta"] for d in _docs().values()
            if any(w in (str(d["meta"]) + d["body"]).lower() for w in words)]
    return {"isError": False, "results": hits, "count": len(hits)}


def fetch_document(doc_id):
    d = _docs().get(doc_id)
    if not d:
        return {"isError": True, "errorCategory": "validation", "isRetryable": False,
                "message": f"No document with id {doc_id}."}
    return {"isError": False, **d}


def catalog():
    return [{k: d["meta"][k] for k in ("id", "title", "published")} for d in _docs().values()]


if MODE == "search":
    mcp.tool("search_archive", SEARCH_DESC,
             {"query": {"type": "string", "description": "Keywords, e.g. 'e-bike adoption survey'"}},
             required=["query"])(search_archive)
else:
    mcp.tool("fetch_document", FETCH_DESC, {"doc_id": {"type": "string"}}, required=["doc_id"])(fetch_document)
    mcp.resource("archive://catalog", "Archive catalog",
                 "Ids, titles and dates of every document in the archive.")(catalog)

if __name__ == "__main__":
    mcp.run()
