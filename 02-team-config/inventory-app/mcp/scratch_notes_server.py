"""PERSONAL experimental MCP server (Exercise 2, step 4).

Register it at user scope (it goes into ~/.claude.json, not the repo), e.g.:
  claude mcp add --scope user scratch-notes -- python3 /ABSOLUTE/PATH/TO/scratch_notes_server.py
"""
import json
from pathlib import Path
from mini_mcp import MiniMCP

NOTES = Path(__file__).with_name("scratch-notes.json")
mcp = MiniMCP("scratch-notes")


@mcp.tool("save_note", "Save a short personal note for later.",
          {"text": {"type": "string"}}, required=["text"])
def save_note(text):
    notes = json.loads(NOTES.read_text()) if NOTES.exists() else []
    notes.append(text)
    NOTES.write_text(json.dumps(notes, indent=1))
    return {"isError": False, "saved": len(notes)}


@mcp.tool("list_notes", "List all personal notes saved so far.", {})
def list_notes():
    return {"isError": False, "notes": json.loads(NOTES.read_text()) if NOTES.exists() else []}


if __name__ == "__main__":
    mcp.run()
