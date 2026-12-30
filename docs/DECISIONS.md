# Decision log
Format: date, decision, options considered, choice, reason, when to revisit.

## Already decided during planning
- Separate project and MCP server, not part of Munchy.
- v1 is compare only, on Telegram.
- No database, no offers, no bulk orders, no multi-agent design.
- Limits: 5 per item, Rs 2,000. Good rating: 3.7.

The agent should still quiz the owner on these in M0.

## M0 decisions
| Date | Decision | Options considered | Choice | Reason | When to revisit |
|------|----------|-------------------|--------|--------|-----------------|
| 2026-12-30 | Swiggy terms | email first / skip email / one-platform only | Skip email; use Swiggy MCP without written permission. If blocked, fall back to Zepto only. | Avoids email "problems"; believes open-source can't be taken down | If Swiggy returns 403 / blocks account — then Zepto only |
| 2026-12-30 | Fallback if Swiggy blocked | Zepto only / computer-user browsing route | Zepto only | Computer-user browsing violates SECURITY.md (no scraping / bypassing access controls) | Never — scraping stays out of scope |
