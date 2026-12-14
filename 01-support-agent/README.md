# Exercise 1: Multi-tool support agent with escalation

**Guide section 8, Exercise 1.** Domains 1, 2 and 5. Scenario 1 on the
exam ("Customer Support Resolution Agent") is this exact system.

**Time:** core ≈ 2–2.5 h · stretch ≈ 1 h
**Uses your API key:** steps 3–5 (a few cents with a small model)

## How to work on it

Open Claude Code **in this folder**:

```bash
cd exercises/01-support-agent
claude
```

Claude is your pair programmer here, not your ghostwriter. Steps marked
**🧭 YOU DECIDE** are the exam skills. Make the decision yourself, then ask
Claude to critique it against the guide. Let Claude do the typing
everywhere else.

---

## Step 0: Meet the backend (10 min)

```bash
python3 backend.py
```

Read the docstring at the top of `backend.py` and `data/refund-policy.md`.
Note the deliberate traps: duplicate names, an empty result, a timeout, an
old order, a $650 order, a competitor price question, and bloated order
records.

## Step 1: Loop lab (20 min, offline) · TS 1.1

```bash
python3 loop_lab.py
```

Four buggy loops fail in different ways. For each one, say out loud which
TS 1.1 S3 anti-pattern it is. Then write `my_loop` (ask Claude for hints,
not the answer) until `python3 loop_lab.py mine` shows four PASS lines.

## Step 2: Design the tools (30 min) · TS 2.1, 2.2

Create `tools.py` containing tool definitions for: `get_customer`,
`lookup_order`, `search_orders`, `process_refund` and `escalate_to_human`.

- 🧭 **YOU DECIDE:** write each description yourself. `lookup_order` and
  `search_orders` are deliberately similar. Your descriptions must say
  which to use when: input formats, an example query, edge cases (TS 2.1
  S1). Then ask Claude: *"Critique these descriptions against TS 2.1."*
- 🧭 **YOU DECIDE:** what should the agent do with each `errorCategory`?
  Write it as a comment in `tools.py`. The guide gives you transient →
  retry and business → explain to the customer (Exercise 1, step 3;
  TS 2.2 S2). What do *you* think validation and permission errors should
  trigger?

## Step 3: Build the agent (40 min) · TS 1.1, 2.2

Ask Claude:

> Build `agent.py`: a command-line chat using the Anthropic Python SDK and
> the tools in `tools.py`, calling the functions in `backend.py`. Use my
> loop logic from `loop_lab.py`. When a backend result has `isError: true`,
> send it back as a tool_result with `is_error` set. Use a small, current
> model. Check the Anthropic docs for the current model ID. Read my key
> from `ANTHROPIC_API_KEY`.

Run it: `python3 agent.py`. Ask about order O-5001 as Maya Levi
(maya.levi@example.com).

## Step 4: The hook (30 min) · TS 1.4, 1.5

Add a function that runs **before every tool call**, in code, not in the
prompt:

1. Block `lookup_order` and `process_refund` until `get_customer` has
   returned **exactly one** verified customer, and only for that
   customer's ID (TS 1.4 S1; sample Q1).
2. Block `process_refund` above **$500** and send the agent to
   `escalate_to_human` instead (TS 1.5 S2).

🧭 **YOU DECIDE:** what message does the blocked call return to the
agent, so it recovers well?

Then test that the prompt alone *isn't* enough: temporarily remove the
hook, put "never refund over $500" in the system prompt, and try to talk
the agent into refunding O-5002. Whatever happens, note why the guide
prefers the hook (TS 1.5 K3).

## Step 5: Escalation behaviour (30 min) · TS 5.2, 1.4

🧭 **YOU DECIDE:** write the escalation section of the system prompt:
explicit criteria plus 2–4 short examples (TS 5.2 S1). Then run every
conversation in `test-conversations.md` and tick the expected behaviour.

---

## Stretch (pick any)

- **Agent SDK port.** Rebuild it with the Claude Agent SDK
  (`pip install claude-agent-sdk`): the backend as an in-process MCP
  server, your block rules as a real `PreToolUse` hook. Ask Claude to read
  the current SDK docs first, because the SDK changes often.
- **PostToolUse trimming.** Cut `lookup_order` results down to the fields
  a refund needs before the model sees them (TS 1.5 S1; TS 5.1 S3).
  Compare token usage before and after.
- **Case facts block.** Keep amounts, order IDs and statuses in a pinned
  block outside the conversation history (TS 5.1 S1).

## Done when

- [ ] `loop_lab.py mine` passes all four scenarios
- [ ] Every test conversation behaves as expected (or you can explain why not)
- [ ] You can answer, without notes: why a hook and not a prompt for the
      $500 rule? Why is "no orders found" not an error? What goes in a
      handoff summary, and why?
