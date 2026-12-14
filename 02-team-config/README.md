# Exercise 2: Configure Claude Code for a team

**Guide section 8, Exercise 2.** Domains 3 and 2. Scenarios 2, 4 and 5 sit
on top of this.

**Time:** core ≈ 2–2.5 h · stretch ≈ 45 min
**Uses your API key:** no. It uses Claude Code with your subscription.

You'll configure `inventory-app/`, a small pretend team project, the way
the guide says a team should. Every file you create is something the exam
asks "where should this go?" about.

## Step 0: Make it a repo (10 min)

```bash
cd exercises/02-team-config/inventory-app
git init && git add . && git commit -m "Initial import"
python3 -m unittest discover -s . -p "test_*.py"     # 2 tests fail on purpose
claude
```

In Claude Code, run `/memory`. Notice it shows the **tutor's** CLAUDE.md
from two folders up. CLAUDE.md files in parent directories load too. That's
the hierarchy (TS 3.1 K1) in action.

## Step 1: Project CLAUDE.md with @import (20 min) · TS 3.1

🧭 **YOU DECIDE** what is *universal* (every task, every file) and what
isn't. Create `inventory-app/CLAUDE.md` with only the universal standards,
and `@import` the testing standards:

```markdown
# Inventory app
- ...your universal rules...
@docs/testing-standards.md
```

Check with `/memory` (the guide's command; `/context` also lists loaded
files). Then answer: if you had put these lines in `~/.claude/CLAUDE.md`,
what would a teammate who clones the repo get? Confirm with `git status`
which files the team will actually receive (TS 3.1 K2, S1).

## Step 2: Path-specific rules (25 min) · TS 3.3

Create two rule files:

- `.claude/rules/api.md` with `paths: ["src/api/**/*"]`, containing the
  content of `docs/api-conventions.md`.
- `.claude/rules/testing.md` with `paths: ["**/test_*.py"]`. Test files
  live next to their modules, all over the tree. That's why a glob beats
  a folder CLAUDE.md here (TS 3.3 S3; sample Q6).

Test it: run `/context`, ask Claude to read `src/models/test_stock.py`,
then run `/context` again. The testing rule should appear only after a
matching file is touched (TS 3.3 K2).

🧭 **YOU DECIDE:** now that the rule exists, should `@docs/testing-standards.md`
stay in CLAUDE.md? (Hint: always-loaded vs loaded-when-relevant, TS 3.2 S5
and TS 3.3 K2.)

## Step 3: A team slash command and a forked skill (25 min) · TS 3.2

- `.claude/commands/review.md`: a `/review` command that reviews the
  current changes against the team standards. It's committed, so every
  developer gets it (TS 3.2 S1; sample Q4).
- `.claude/skills/map-codebase/SKILL.md`: a skill that maps the codebase
  structure. It's verbose, so give it frontmatter:
  ```yaml
  ---
  description: Map the structure of this codebase and how modules depend on each other
  context: fork
  allowed-tools: Read Grep Glob
  argument-hint: "[folder to map, e.g. src/]"
  ---
  ```
  Run `/map-codebase` with no argument and with `src/`. Notice that the
  long exploration stays out of your main conversation (TS 3.2 K3, S2), the
  skill can't edit files (S3), and the hint shows up (S4).

## Step 4: Team and personal MCP servers (25 min) · TS 2.4

1. **Team server.** Create `inventory-app/.mcp.json`:
   ```json
   {
     "mcpServers": {
       "warehouse-stock": {
         "command": "python3",
         "args": ["mcp/stock_server.py"],
         "env": { "INVENTORY_API_TOKEN": "${INVENTORY_API_TOKEN}" }
       }
     }
   }
   ```
   Quit Claude, run `export INVENTORY_API_TOKEN=demo-token`, and start it
   again. Approve the server when asked. The token isn't in the repo, only
   the variable name is (TS 2.4 K2, S1).
2. **Personal server.** Register the scratch-notes server at **user** scope
   (it goes into `~/.claude.json`, not the repo):
   ```bash
   claude mcp add --scope user scratch-notes -- python3 "$PWD/mcp/scratch_notes_server.py"
   ```
3. Run `/mcp`: both servers are connected at the same time (TS 2.4 K3).
   Ask "which products need reordering?". Does Claude use the MCP tool or
   go grepping the code? If it greps, 🧭 **YOU DECIDE** how to fix the
   tool *description* (TS 2.4 S3).
4. Ask Claude to read the `warehouse://catalog` resource. Why does a
   catalog resource save exploratory tool calls (TS 2.4 K4)?
5. Clean up afterwards: `claude mcp remove scratch-notes -s user`.

## Step 5: Plan mode vs direct execution (30 min) · TS 3.4, 3.5

Three tasks. 🧭 **YOU DECIDE** the mode *before* you start each one, then
see if you were right.

| Task | Prompt to give Claude |
|---|---|
| A | "`test_summary_of_empty_order` fails with ZeroDivisionError. Fix it." |
| B | "Migrate everything off `utils/legacy_money.py` to `utils.money.Money`, then delete legacy_money." |
| C | "Add low-stock alerts. Ops hasn't decided between email, a webhook, or a message queue." |

(Shift+Tab cycles into plan mode.) For **C**, try the interview pattern:
"Before planning, ask me the questions you need answered" (TS 3.5 K3, S3).

## Step 6: Trace a wrapper (15 min) · TS 2.5

Before task B, answer this: **which files call any helper that
`src/utils/__init__.py` re-exports?** Ask Claude to do it only with Grep
and Glob, and tell it the method: list every exported name first, then
search for each one (TS 2.5 S5). Then try the shortcut, grepping for
`from ..utils import`, and count which callers it misses.

---

## Stretch

- Add a personal variant of `/review` in `~/.claude/commands/` under a
  **different name** (`/review-strict`), so you don't shadow the team one
  (TS 3.2 K4).
- CI rehearsal (TS 3.6): run
  `claude -p "/review" --output-format json --json-schema '<a findings schema>'`
  and look at `structured_output`. This is what a pipeline would post as
  inline PR comments.

## Done when

- [ ] `/memory` shows your project CLAUDE.md; `git status` shows exactly which config is shared
- [ ] The testing rule loads only after a test file is touched
- [ ] `/map-codebase` runs forked and can't edit files
- [ ] Both MCP servers are connected together; no secret is committed
- [ ] You can say why A was direct, B was plan-then-direct, and C was plan + interview
- [ ] Step 6: you found the callers the shortcut misses
