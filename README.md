# Tolmol

**Weigh before you buy.** A chat agent and MCP server that compares your grocery basket across Indian quick-commerce apps (Zepto, Swiggy Instamart) using your own accounts.

## The Problem

To find the best price you open multiple apps, repeat the same search, add up delivery fees, and try to remember what you bought last time. Prices differ, fees differ, and there's no single view.

## What Tolmol Does

You send a message like `milk 2, bread 1, eggs 6` to the Telegram bot. It:

1. Searches **Zepto** and **Swiggy Instamart** in parallel using their official MCP APIs (your logged-in accounts)
2. Matches identical products across platforms (same brand, pack size, variant)
3. Calculates the **real total** including delivery fees (fees only visible from cart)
4. Ranks results using a Bayesian average rating (shrinks low-review items toward category average)
5. Returns a formatted comparison with two picks:
   - **Cheapest** — lowest total (flagged if unrated)
   - **Best value** — lowest total among items rated ≥ 3.7 (adjusted)
6. Shows platform name and fees in every line — no hidden aggregation

## Example Output

```
🛒 Comparison Results

📝 Basket: milk x2, bread x1

🏪 Zepto — ₹166.00 (fees ₹50.00)
  • Amul Gold Milk 500ml x2 — ₹60.00
  • Harvest Gold Bread 400g x1 — ₹56.00

🏪 Swiggy — ₹171.00 (fees ₹50.00)
  • Amul Gold Milk 500ml x2 — ₹64.00
  • Harvest Gold Bread 400g x1 — ₹57.00

💰 Cheapest: Zepto — ₹166.00
⭐ Best value: Zepto — ₹166.00

💡 Fees included. Prices checked just now.
```

## Why It Was Built

- **Owner-only first** — single user, self-hosted, no multi-tenant complexity
- **Your accounts, your data** — uses official MCP APIs, no scraping, no reverse engineering
- **Safe by design** — nothing ordered without explicit approval; ₹5/item and ₹2000 caps enforced in code
- **Fast** — parallel search, 30s timeout, sub-millisecond ranking
- **Auditable** — every decision logged, evals with 50 test cases covering adversarial inputs

## Architecture

```
Telegram Bot (allowlisted users)
    │
    ▼
LangGraph Agent (parsing, matching, explanation)
    │
    ▼
Tolmol MCP Server (totals, ranking, limits, approval)
    │
    ├── Zepto Adapter → mcp.zepto.co.in/mcp
    └── Swiggy Adapter → mcp.swiggy.com/im
```

**Layers exist for a reason:**
- **Own MCP server** — one product format, one place for rules, reusable
- **Adapters** — platform differences isolated
- **LangGraph** — pause/resume for approval flows
- **Telegram** — fast setup, buttons for approval

See `docs/ARCHITECTURE.md` for data model, matching rules, ranking formula, and flow.

## Security Rules (Non-Negotiable)

- No UPI PIN, card numbers, or CVV ever requested/stored
- No stored-mandate or reserve payment features
- ₹5/item and ₹2000 order caps enforced in code
- Approval via Telegram button — bound to exact platform, items, total; single-use; expires in 10 min
- Never retry checkout blindly — unknown state → check platform orders, tell user to verify app/UPI
- Allowlisted Telegram user IDs only
- Tokens/secrets out of git, logs, chat, fixtures; encrypted at rest
- Bounded LRU caches (10k updates, 1k sessions) with TTL cleanup
- Defense-in-depth: validation at bot AND server layer

See `docs/SECURITY.md` for full rules.

## Quick Start

```bash
# 1. Clone & setup
git clone <repo>
cd tolmol
cp .env.example .env
# Edit .env with your tokens

# 2. Install deps
pip install -e ".[dev]"

# 3. Run tests
python -m pytest tests/unit/ -v          # 58 unit tests
python evals/scripts/run_eval.py         # 50 eval cases (100% pass)
python -m mypy src/                       # strict type check
```

## Configuration

Copy `.env.example` to `.env` and fill:

```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_ALLOWED_USER_IDS=123456789,987654321
LLM_API_KEY=...
LLM_MODEL=...
```

## How It Works (User Flow)

1. **Start** — `/start` shows help
2. **Ask** — Send `milk 2, bread 1, eggs 6` (qty optional, defaults to 1)
3. **Compare** — Bot searches both platforms, matches products, shows comparison
4. **Approve** — (v2) Inline button to approve exact cart + total
5. **Checkout** — (v2) Bot builds cart, you pay in platform app
6. **History** — (v3) Past orders inform future suggestions

## Current Status

- **M0–M5 complete** — comparison working via Telegram bot
- **58 unit tests + 50 evals passing** — 100% pass rate
- **Mypy strict clean** — no type errors
- **v1 scope** — Zepto + Swiggy search & compare (no checkout yet)
- **Next: M6** — cart + checkout with approval on one platform

## Project Structure

```
src/tolmol/
  core/           # Product, Quote models; matching, ranking, limits
  adapters/       # Zepto, Swiggy platform-specific parsing
  server/         # MCP tools: search_products, compare_basket
  bot/            # Telegram bot: allowlist, parsing, limits, reply
tests/
  unit/           # Core logic + bot behavior
  fixtures/       # Sanitized platform responses
evals/
  dataset.json    # 50 labeled test cases
  scripts/run_eval.py
docs/
  PRD.md          # Product requirements
  ARCHITECTURE.md # Technical design
  SECURITY.md     # Hard rules
  ROADMAP.md      # Milestones
  DECISIONS.md    # Decision log
  EVALS.md        # Evaluation plan
```

## Why Not Just Use Price Comparison Sites?

| Feature | Price Sites | Tolmol |
|---------|-------------|--------|
| Your accounts | ❌ | ✅ (official MCP) |
| Real fees | ❌ | ✅ (from cart) |
| Your history | ❌ | ✅ (v3) |
| Safe approval | ❌ | ✅ (button + caps) |
| No tracking | ❓ | ✅ (self-hosted) |
| Open source | ❓ | ✅ (MIT) |

## License

MIT — free to use, modify, self-host.