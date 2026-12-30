# Tolmol

**Weigh before you buy.** A chat agent and MCP server that compares a grocery basket across Indian quick-commerce apps.

Status: **M4 complete** — Telegram bot working, 108 tests passing (58 unit + 50 evals)

## How to start
1. Unzip into an empty folder and run `git init`.
2. Open the folder in your coding agent. Claude Code reads `CLAUDE.md`; other agents read `AGENTS.md`.
3. Say: `Read CLAUDE.md and docs/, then start milestone M0.`
4. The agent explains each decision, quizzes you, then builds.

## Read first
`docs/PRD.md`, then `docs/ROADMAP.md`. M0 is a gate: platform terms may block cross-platform comparison.

## Milestones
| Milestone | Status | Description |
|-----------|--------|-------------|
| M0: Gate | ✅ Done | Swiggy terms reviewed; proceeding with Zepto + Swiggy (accepting 403 risk) |
| M1: Connect | ✅ Done | Zepto MCP tools listed; Swiggy documented (403, invite-only) |
| M2: Core logic | ✅ Done | Product/Quote models, adapters, matching, ranking, limits; 39 tests pass |
| M3: MCP Server | ✅ Done | `search_products`, `compare_basket` tools; fixtures; mypy clean |
| M4: Telegram | ✅ Done | Allowlist, duplicate handling, 24h session expiry, qty/total limits; 19 tests |
| M5: Evals | ✅ Done | 50 eval cases, 100% pass; baseline below |
| M6: Checkout | ⏳ Next | One platform, approval button, caps, unknown-state handling |

## Eval Baseline (M5)
Run: `python evals/scripts/run_eval.py`

| Metric | Value |
|--------|-------|
| Test cases | 50 |
| Pass rate | 100% (50/50) |
| Avg latency | 0.6 ms |
| Coverage | Single items, multi-item baskets, qty limits (0-5), total limit (₹2000), adversarial (XSS, SQLi, path traversal), sanitization |

All evals use milk fixture fallback (Zepto 3 products, Swiggy 3 products). Each query loads fixture fresh; qty applied when query string in product name.

## Quick test
```bash
# Unit tests
python -m pytest tests/unit/ -v

# Evals
python evals/scripts/run_eval.py

# Type check
python -m mypy src/
```

## Configuration
Copy `.env.example` to `.env` and fill:
```
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_ALLOWED_USER_IDS=123456789,987654321
LLM_API_KEY=...
LLM_MODEL=...
```

## Architecture
See `docs/ARCHITECTURE.md` for data model, matching rules, ranking formula, and flow.

## Security
See `docs/SECURITY.md` for hard rules: no UPI PIN/card storage, allowlist-only bot, bounded caches (LRU), defense-in-depth validation, qty/total limits enforced at bot and server.