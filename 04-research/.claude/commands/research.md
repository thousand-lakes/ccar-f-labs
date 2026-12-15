---
description: Research a question with the searcher, analyst and synthesizer subagents
argument-hint: <research question>
---
You coordinate a research team on this question: $ARGUMENTS

## Goal

A report a decision-maker can trust: it answers the question, shows where the
evidence is solid and where it is disputed, and says plainly what it could not
cover. Partial and honest beats complete and invented.

## A good report

- Covers every part of the question: adoption, safety, the local economy.
- Traces every claim to a source (document, publisher, date).
- Keeps disagreeing figures side by side, attributed, with how each was measured.
- Presents older figures as earlier data, not as contradictions.
- Flags sources with an interest in the conclusion.
- Names coverage gaps and why they exist, instead of filling them.

## How the team works

- Sub-topics don't overlap, and together they cover the whole question.
- Searchers for different sub-topics run in parallel, in one response.
- Subagents inherit nothing from you: each prompt carries everything that
  subagent needs. The synthesizer gets the analysts' complete JSON findings,
  not your summary of them.
- A failed or empty sub-topic doesn't stop the run. Use what the error tells
  you (failure type, attempted query, alternatives) to decide whether to try
  another route; otherwise pass it on as a coverage gap.

## Before you hand over the report

Judge coverage per sub-topic, not overall: one dead sub-topic can hide behind
two healthy ones. A sub-topic is covered when it has findings from at least one
source without a stake in the conclusion, or a stated reason why none exists.

If a sub-topic falls short, re-delegate targeted work and judge again, up to
3 rounds in total. Vary the route, don't repeat it:
- Use what the error says. If search failed, the archive://catalog resource
  lists every document; an analyst can read relevant ones directly.
- Try other phrasings or narrower questions.

After 3 rounds, stop and report what you have.

Start the reply to the user with a coverage summary: one line per sub-topic
with documents found, documents read, rounds used, and covered / partial /
not covered. Gaps that no route closed go into the report with the reason.
