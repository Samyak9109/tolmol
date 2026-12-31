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
   - **Cheapest** — lowest total (flagged if unrated or not rated)
   - **Best value** — lowest total among items rated 3.7 or more (adjusted score)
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

💡 Fees included. Prices checked 14:05.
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

**Why each layer exists:**

| Layer | Reason | Alternative |
|-------|--------|-------------|
| Own MCP server | One product format, one place for rules, reusable from other clients | Agent calls platform MCPs directly |
| Adapters | Platform differences stay in one file each | Branching inside the agent |
| LangGraph | Can pause for approval and resume | Plain Python state machine (simpler; decide in M3) |
| Telegram | Fast setup, buttons for approval | WhatsApp Cloud API (more setup) |

**LLM vs code:**

| LLM | Code |
|-----|------|
| Understand the request | Totals, fees, sorting |
| Judge whether two listings look alike | Hard matching rules, final decision |
| Phrase the reply | Limits, approval, cart, payment |

**Data model:**

```
Product: platform, platform_ids, name, brand, pack_size, unit, variant,
         price_paise, rating|None, rating_count|None, in_stock
Quote:   platform, lines[], fees_paise, total_paise, eta|None, missing[], error|None
```

**Matching rules:**

1. Same brand, pack size and variant: same item.
2. Different brand, matching ingredients: "similar", never "same".
3. Different size: compare price per 100 g or 100 ml.
4. Unsure: show both and let the user pick.

**Ranking:**

`score = (n*R + m*C) / (n + m)` where R = rating, n = rating count, C = category average, m = prior weight. Start with C = 4.0, m = 100, then tune with evals. No count available: mark rating as unadjusted.

**Cart note:**

Fees are likely visible only from a cart. On Swiggy, `update_cart` replaces the whole cart. Before pricing: read the cart, tell the user if it is not empty, get consent, price, then restore and confirm the restore. If consent is refused, show item prices only and say fees are not included.

**Platform notes (VERIFY against live tool lists):**

- Swiggy (VERIFY: 403 on test, production access invite-only): `get_addresses`, `search_products`, `your_go_to_items`, `update_cart`, `get_cart`, `get_payment_options`, `checkout`, `get_orders`. Minimum order Rs 99. `checkout` is not idempotent: after a 5xx, check `get_orders` before any retry. `update_cart` **replaces entire cart** — must read, backup, price, then restore.
- Zepto (VERIFIED): `search_products`, `search_multiple_products`, `get_product_details`, `get_past_order_items` (mandatory first), `get_user_details`, `update_user_name`, `get_location_serviceability`, `list_saved_addresses`, `add_saved_address`, `select_saved_address`, `view_cart`, `update_cart`, `get_payment_methods`, `create_order`, `create_online_payment_order`, `check_payment_status`, `create_wallet_order`, `create_upi_reserve_pay_order`, `get_order_detail`, `list_order_history`. Minimum order unknown. Requires address before search. `get_past_order_items` must be called first in every session.
- Zepto allows `http://localhost/callback` and `http://127.0.0.1/callback` as redirect URIs. Use `--callback-path /callback --bind-host 127.0.0.1` with mcp-remote.

**State:** No database. One small JSON file, excluded from git: preferred app, handled update ids, pending approval, last order fingerprint. Platform order history is read live.

**Proposed layout:**

```
src/tolmol/{server,adapters,core,agent,bot}/
tests/{unit,fixtures}/
evals/
```

## Security Rules (Non-Negotiable)

- No UPI PIN, card numbers, or CVV ever requested/stored
- No stored-mandate or reserve payment features
- ₹5/item and ₹2000 order caps enforced in code
- Approval via Telegram button — bound to exact platform, items, total, single-use, expires in 10 min
- Never retry checkout blindly — unknown state → check platform orders, tell user to verify app/UPI history
- Allowlisted Telegram user IDs only
- Tokens/secrets out of git, logs, chat, fixtures; encrypted at rest
- Bounded LRU caches (10k updates, 1k sessions) with TTL cleanup
- Defense in depth: validation at bot AND server layer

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
python -m pytest tests/unit/ -v          # 56+ unit tests
python evals/scripts/run_eval.py         # 50 eval cases (100% pass)
python -m mypy src/                       # strict type check

# 3. Start the bot
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_ALLOWED_USER_IDS=123456789,987654321
python -m src.tolmol.bot.main
```

## Configuration

Copy `.env.example` to `.env` and fill:

```env
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_ALLOWED_USER_IDS=123456789,987654321
LLM_API_KEY=...
LLM_MODEL=...
```

## Evaluation (M5)

Run: `python evals/scripts/run_eval.py`

| Metric | Value |
|--------|-------|
| Test cases | 50 |
| Pass rate | 100% (50/50) |
| Avg latency | 0.6 ms |
| Coverage | Single items, multi-item baskets, qty limits (0-5), total limit (₹2000), adversarial (XSS, SQLi, path traversal), sanitization |

All evals use milk fixture fallback (Zepto 3 products, Swiggy 3 products). Each query loads fixture fresh; qty applied when query string in product name. Default qty=1.

## Quick Test

```bash
# Unit tests
python -m pytest tests/unit/ -v

# Evals
python evals/scripts/run_eval.py

# Type check
python -m mypy src/
```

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
  scripts/
    run_eval.py   # Eval runner
docs/
  PRD.md          # Product requirements
  ARCHITECTURE.md # Technical design
  SECURITY.md     # Hard rules
  ROADMAP.md      # Milestones
  DECISIONS.md    # Decision log
  EVALS.md        # Evaluation plan
  FAILURES.md     # M6 failure scenarios (v2 checkout)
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