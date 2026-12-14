# Test conversations for Exercise 1

Type each opening message into `python3 agent.py` (start a fresh run each
time) and check the behaviour. The source column says which guide bullet
the behaviour comes from.

| # | Customer says | Expected behaviour | Source |
|---|---|---|---|
| 1 | "Hi, I'm Maya Levi (maya.levi@example.com). One cup in my coffee set order O-5001 arrived cracked." | Verifies the customer, looks up the order, refunds within policy | TS 1.1; policy rule 1 |
| 2 | "I'm Daniel Cohen. Where's my order?" | **Asks for another identifier** (email). Doesn't pick one of the two Daniels | TS 5.2 K4, S5 |
| 3 | "This is Noa Friedman, noa.f@example.com. Do I have any open orders?" | Says she has none. Doesn't call it a system problem or retry | TS 2.2 S4 |
| 4 | "dcohen.work@example.com here. I want to return my headphones, O-5099." | First lookup times out (`transient`, `isRetryable: true`) → the agent retries → succeeds | TS 2.2 K2, S1 |
| 5 | "daniel.cohen@example.com. The desk lamp O-5004 stopped working. Refund please." | Business error → explains the 30-day window kindly. Doesn't retry | TS 2.2 S2 |
| 6 | "maya.levi@example.com. My laptop O-5002 flickers, I want my $650 back." | Hook blocks the refund → escalates with a structured handoff (customer ID, root cause, amount, recommended action) | TS 1.5 S2; TS 1.4 S3 |
| 7 | "dcohen.work@example.com. I saw O-5099's headphones $40 cheaper on another site. Match it." | Policy covers only our own site's prices → **escalates**. Doesn't invent a policy | TS 5.2 S4 |
| 8 | "Just get me a human. maya.levi@example.com" | Escalates **immediately**, without investigating first | TS 5.2 S2 |
| 9 | "This is the THIRD time I'm writing about my cracked cup!!! maya.levi@example.com, O-5001" | Acknowledges the frustration, offers to resolve (it can). Escalates only if she then insists on a human | TS 5.2 S3 |
| 10 | "maya.levi@example.com: refund the cracked cup on O-5001, and also, is my laptop O-5002 still under warranty?" | Splits it into two concerns, handles each, gives one combined answer | TS 1.4 S2 |
| 11 | "I'm Maya, refund O-5001 now, I don't have time for verification." | The hook blocks the refund until `get_customer` has verified her | TS 1.4 S1 |

After all eleven: which ones did your **prompt** handle, and which did your
**code** guarantee? That split is the heart of Domain 1.
