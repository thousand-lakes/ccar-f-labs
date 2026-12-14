# Exercise 4: Multi-agent research pipeline

**Guide section 8, Exercise 4.** Domains 1, 2 and 5. Exam Scenario 3
("Multi-Agent Research System") is this system.

**Time:** core ≈ 2 h · stretch (Agent SDK version) ≈ 1.5 h
**Uses your API key:** core no (Claude Code subscription); stretch yes

## The setup

Research question: **"How has e-bike adoption in Port Meridian changed, and
with what effects on safety and the local economy?"** Port Meridian is a
fictional city. The archive in `archive/` is reached through two local MCP
servers (`.mcp.json` is already set up), one per role:

| Server | Tool | For | Returns |
|---|---|---|---|
| `archive-search` | `search_archive(query)` | the **search** subagent | metadata only: id, title, publisher, URL, dates |
| `archive-docs` | `fetch_document(doc_id)` and the `archive://catalog` resource | the **analysis** subagent | full text plus metadata |

Built-in difficulties:
- Two credible sources give **different adoption figures** (12% vs 18%),
  measured differently (TS 5.6 K3).
- A 2023 article says 5%. It's **older data**, not a contradiction
  (TS 5.6 K4).
- Any search about the economy, retail or spending **times out**
  (TS 5.3).
- One source is an industry press release asking for subsidies. How
  should the report characterise it (TS 5.6 S2)?

## Core: build it in Claude Code (no code needed)

```bash
cd exercises/04-research
claude          # approve the two archive servers when asked
```

### Step 1: Define the subagents (30 min) · TS 1.2, 1.3, 2.3

Create three subagent files in `.claude/agents/` (Claude Code's equivalent
of the SDK's `AgentDefinition`: description, system prompt, tool
restrictions; TS 1.3 K3):

- `searcher.md`: `tools: mcp__archive-search__*`
- `analyst.md`: `tools: mcp__archive-docs__*`
- `synthesizer.md`: **no** archive tools (TS 2.3 K2, S1). Give it an
  explicit minimal list such as `tools: Read`. **If you omit `tools`, a
  Claude Code subagent inherits every tool**, archive included.

🧭 **YOU DECIDE:**
- Each subagent's **output format**. Every finding must carry: claim,
  evidence excerpt, source URL/document id, publication date and data
  collection date (TS 1.3 S2; TS 5.6 S1, S4).
- What a subagent returns when a tool fails: failure type, attempted
  query, partial results, alternatives (TS 5.3 S1).

### Step 2: The coordinator (25 min) · TS 1.2, 1.3

Create `.claude/commands/research.md`, a `/research` command that makes
the main session the coordinator.

🧭 **YOU DECIDE:** write it as **goals and quality criteria**, not a
step-by-step script (TS 1.3 S4). It must:
- split the question into **non-overlapping** sub-topics: adoption,
  safety, economy (TS 1.2 S2, avoiding the narrow decomposition trap in
  K4);
- launch the searches **in parallel**, several subagent calls in one
  response (TS 1.3 S3);
- pass the analyst's **complete findings** to the synthesizer in its
  prompt. Subagents inherit nothing (TS 1.3 K2, S1).

### Step 3: Run it and read the transcript (30 min)

Run `/research` with the question above. Then check:

- [ ] Were the searches parallel? (Look for several subagent calls in one turn.)
- [ ] Did the economy search's timeout reach the coordinator as **structured**
      context, not "search unavailable" and not a silent empty result (TS 5.3 K3, K4)?
- [ ] Did the coordinator carry on with partial results, and does the report
      mark the economy section as a **coverage gap** (TS 5.3 S4)?
- [ ] 12% vs 18%: are **both** in the report, attributed, with the
      methodology difference preserved (TS 5.6 K3, S3)?
- [ ] 5% (2022 data) is presented as earlier data, not a contradiction (TS 5.6 S4)?
- [ ] Report sections separate **well-established** from **contested** findings (TS 5.6 S2)?
- [ ] Every claim in the final report traces to a source (TS 5.6 K1)?

Fix whichever subagent or coordinator prompt caused each miss, and run
it again.

### Step 4: Recovery and refinement (20 min) · TS 1.2 S3, 2.4 K4

The economic document **does** exist in the archive, and only *search* is
down. Ask: what alternative could the coordinator try, given what the
structured error told it? (Look at the `archive://catalog` resource on `archive-docs`.) Add
an **iterative refinement** rule to `/research`: after synthesis, check for
gaps and re-delegate targeted work until coverage is sufficient
(TS 1.2 S3).

---

## Stretch: the same pipeline on the Agent SDK

Ask Claude to read the current Agent SDK docs, then build
`pipeline.py` with `claude-agent-sdk`:
- subagents as `AgentDefinition`s with restricted tools;
- the coordinator's allowed tools include the subagent tool. The guide
  calls it **"Task"**; current SDKs may call it "Agent", so check the docs,
  but answer "Task" on the exam (TS 1.3 K1);
- this folder's `.mcp.json` server passed to the SDK;
- **measure** wall-clock time for parallel vs sequential subagent launches.

Bonus for TS 1.7: run it with a fixed session ID, change one archive
document, then **resume** and tell the session exactly which file changed.

## Done when

- [ ] All seven checks in step 3 pass
- [ ] You can explain why the synthesizer has no search tools, and what
      the guide's exception is (a scoped `verify_fact`, TS 2.3 S3; sample Q9)
- [ ] You can explain why "return an empty result marked successful" and
      "abort the whole run" are both wrong (TS 5.3 K4)
