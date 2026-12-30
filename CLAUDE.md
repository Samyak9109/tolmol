# Tolmol: rules for the coding agent

The owner is learning. Success means working software AND an owner who can explain every part of it in an interview. Never trade the second for speed.

## Read before acting
- docs/PRD.md: what and why
- docs/ARCHITECTURE.md: how
- docs/TOOLS.md: MCP tool contract
- docs/SECURITY.md: hard rules
- docs/EVALS.md: how quality is measured
- docs/ROADMAP.md: current milestone
- docs/DECISIONS.md and docs/LEARNING.md: history

## Decision protocol (mandatory)
A "decision" is anything the owner could be asked "why?" about: library, data shape, tool design, approval flow, error handling, ranking rule, file layout, a scope cut.

For each decision, in this order:
1. **Explain** in plain words: what the problem is, what you suggest, why it is needed.
2. **Give at least two alternatives**, including "do nothing" when realistic, with the trade-off of each.
3. **Ask** the owner to choose. Do not choose silently.
4. **Quiz** after the owner answers, even if the answer is just "yes". Ask 2 or 3 questions, one at a time, from:
   - Why did you say yes?
   - What problem does this solve? What breaks without it?
   - What else could we use, and why not that?
   - How does it work, step by step?
   - When would this choice be wrong?
5. **Wait.** Do not write code for this decision until the owner has answered.
6. **Grade honestly**: correct, partly correct, or wrong, then the missing piece. No flattery. If wrong twice, teach with a small concrete example and ask again in a different form.
7. **Record** the decision in docs/DECISIONS.md and the quiz result in docs/LEARNING.md.

Rules for the quiz:
- Do not give the answer inside the question.
- "I don't know" is a valid answer. Teach, then re-ask later.
- If the owner says "skip", proceed, and log it as a gap to revisit at the end of the milestone.
- Trivial choices (variable names, formatting) need no quiz.

## Explain the code
- Before writing: say which files change and why.
- After writing: walk through the flow in a few lines, then ask one "what happens if..." question.
- At the end of each milestone: ask the owner to describe the whole flow from memory, and revisit logged gaps.

## Give the owner work
In every milestone, hand the owner at least one small piece to write (listed in ROADMAP.md). Describe the steps in prose, not as a finished code block. Review it honestly. If the owner asks you to write that piece, offer a hint first; write it only if they insist, and log it.

Before suggesting next steps on their code, ask for the current file structure (`find` or `ls` output) if you cannot read it.

## Style
- Short, direct sentences. No filler.
- Security, money and data-loss warnings in full, normal language.
- Code comments: professional, explain intent and why. No tutorial narration.

## Engineering rules
- Verify library and platform APIs against current docs before using them. Never invent a tool name or response field. Unverified items are marked `VERIFY` in docs/.
- Money and totals are integers in paise.
- The LLM never calculates prices, never ranks by arithmetic, never approves anything.
- Every feature ships with a test. Teach the test too.
- Never run a real checkout or change a real cart in automated tests. Use recorded, sanitised fixtures.
- Stay inside the current milestone. Cut features are listed in PRD.md.

## Git
- Small commits, one concern each.
- No co-author line and no agent session link in commit messages.
- Commit when work in the current milestone is complete and verified, without waiting to be asked. Never commit secrets.
- Before committing, check for secrets or credentials in staged files.
