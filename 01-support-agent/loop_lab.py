"""Loop lab: the agentic loop (TS 1.1) with a FAKE Claude. No API key, no cost.

The fake model returns scripted replies shaped like real API responses
(.stop_reason, and .content blocks of type "text" or "tool_use"). Four
scenarios each catch a different mistake.

  python3 loop_lab.py          run every loop against every scenario
  python3 loop_lab.py mine     run only YOUR loop (my_loop, below)

Your job: work out why each buggy loop fails (the guide names these
anti-patterns in TS 1.1 S3), then write my_loop so it passes all four.
"""
import sys
from types import SimpleNamespace as NS


# ---------------------------------------------------------------- fake model
def text(t):
    return NS(type="text", text=t)


def tool(i, name="lookup_order"):
    return NS(type="tool_use", id=f"toolu_{i}", name=name, input={"order_id": "O-5001"})


class FakeClaude:
    """Replays a script. Refuses to continue if the last tool result is missing."""

    def __init__(self, script):
        self.script, self.calls = script, 0

    def create(self, messages):
        if self.calls > 0:
            prev = self.script[self.calls - 1]
            wanted = {b.id for b in prev.content if b.type == "tool_use"}
            last = messages[-1]
            got = {b.get("tool_use_id") for b in last.get("content", [])
                   if isinstance(b, dict) and b.get("type") == "tool_result"} \
                if isinstance(last.get("content"), list) else set()
            if wanted and not wanted <= got:
                raise RuntimeError("model was not given the tool result it asked for")
        if self.calls >= len(self.script):
            raise RuntimeError("loop kept calling the model after it had already finished (end_turn)")
        reply = self.script[self.calls]
        self.calls += 1
        return reply


def reply(stop, *blocks):
    return NS(stop_reason=stop, content=list(blocks))


SCENARIOS = {
    "chatty": [  # text alongside a tool call
        reply("tool_use", text("Let me look that up for you."), tool(1)),
        reply("end_turn", text("Your order was delivered on Nov 10.")),
    ],
    "says-done": [  # natural-language 'done' while still working
        reply("tool_use", text("All done with the lookup! One more check."), tool(1, "search_orders")),
        reply("tool_use", tool(2)),
        reply("end_turn", text("Refund processed.")),
    ],
    "long-task": [reply("tool_use", tool(i)) for i in range(1, 13)] +
                 [reply("end_turn", text("Checked all 12 orders."))],
    "needs-results": [
        reply("tool_use", tool(1), tool(2, "search_orders")),   # two tools in one reply
        reply("end_turn", text("Both lookups done.")),
    ],
}


def run_tool(block):
    """Stand-in for executing a real tool."""
    return {"isError": False, "result": f"{block.name} ok"}


def tool_results_message(resp):
    return {"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": b.id, "content": str(run_tool(b))}
        for b in resp.content if b.type == "tool_use"]}


# ---------------------------------------------------------------- buggy loops
def loop_text_means_done(model, messages):
    while True:
        resp = model.create(messages)
        messages.append({"role": "assistant", "content": resp.content})
        if any(b.type == "text" for b in resp.content):
            return resp
        messages.append(tool_results_message(resp))


def loop_parses_words(model, messages):
    while True:
        resp = model.create(messages)
        messages.append({"role": "assistant", "content": resp.content})
        words = " ".join(b.text for b in resp.content if b.type == "text").lower()
        if "done" in words or "processed" in words:
            return resp
        messages.append(tool_results_message(resp))


def loop_capped(model, messages):
    for _ in range(10):
        resp = model.create(messages)
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "end_turn":
            return resp
        messages.append(tool_results_message(resp))
    return resp


def loop_forgets_results(model, messages):
    while True:
        resp = model.create(messages)
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "end_turn":
            return resp
        messages.append({"role": "user", "content": "continue"})


# ---------------------------------------------------------------- YOUR loop
def my_loop(model, messages):
    while True:
        resp = model.create(messages)
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "end_turn":
            return resp
        messages.append(tool_results_message(resp))


# ---------------------------------------------------------------- harness
def check(loop, script):
    model = FakeClaude(script)
    try:
        final = loop(model, [{"role": "user", "content": "Help with my order"}])
    except NotImplementedError as e:
        return "TODO", str(e)
    except Exception as e:  # noqa: BLE001
        return "FAIL", str(e)
    if final.stop_reason != "end_turn" or model.calls != len(script):
        return "FAIL", f"stopped after {model.calls} of {len(script)} model calls"
    return "PASS", ""


if __name__ == "__main__":
    loops = [my_loop] if sys.argv[1:] == ["mine"] else \
        [loop_text_means_done, loop_parses_words, loop_capped, loop_forgets_results, my_loop]
    for loop in loops:
        print(f"\n{loop.__name__}")
        for name, script in SCENARIOS.items():
            status, why = check(loop, script)
            print(f"  {status:4}  {name:14} {why}")
