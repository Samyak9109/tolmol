# Architecture

```
Telegram
   |
Bot (allowlisted user id)
   |
LangGraph agent  -- LLM: parse request, match items, explain
   |
Tolmol MCP server  -- plain code: totals, ranking, limits, approval
   |                         |
Zepto adapter          Swiggy adapter      (MCP clients)
   |                         |
mcp.zepto.co.in/mcp    mcp.swiggy.com/im
```

## Why each layer exists
| Layer | Reason | Alternative |
|---|---|---|
| Own MCP server | One product format, one place for rules, reusable from other clients | Agent calls platform MCPs directly |
| Adapters | Platform differences stay in one file each | Branching inside the agent |
| LangGraph | Can pause for approval and resume | Plain Python state machine (simpler; decide in M3) |
| Telegram | Fast setup, buttons for approval | WhatsApp Cloud API (more setup) |

## LLM vs code
| LLM | Code |
|---|---|
| Understand the request | Totals, fees, sorting |
| Judge whether two listings look alike | Hard matching rules, final decision |
| Phrase the reply | Limits, approval, cart, payment |

## Data model
```
Product: platform, platform_ids, name, brand, pack_size, unit, variant,
         price_paise, rating|None, rating_count|None, in_stock
Quote:   platform, lines[], fees_paise, total_paise, eta|None, missing[], error|None
```

## Matching rules
1. Same brand, pack size and variant: same item.
2. Different brand, matching ingredients: "similar", never "same".
3. Different size: compare price per 100 g or 100 ml.
4. Unsure: show both and let the user pick.

## Ranking
`score = (n*R + m*C) / (n + m)` where R = rating, n = rating count, C = category average, m = prior weight. Start with C = 4.0, m = 100, then tune with evals. No count available: mark rating as unadjusted.

## Flow (v1)
1. Message received; skip if the update id was already handled.
2. Parse items and quantities; enforce limits.
3. Search both platforms in parallel, 30 s timeout each.
4. Match listings; code verifies the rules.
5. Get totals (see cart note), rank, reply with attribution per platform.

## Cart note
Fees are likely visible only from a cart. On Swiggy, `update_cart` replaces the whole cart. Before pricing: read the cart, tell the user if it is not empty, get consent, price, then restore and confirm the restore. If consent is refused, show item prices only and say fees are not included.

## Platform notes (VERIFY against live tool lists)
- Swiggy (VERIFY: 403 on test, production access invite-only): `get_addresses`, `search_products`, `your_go_to_items`, `update_cart`, `get_cart`, `get_payment_options`, `checkout`, `get_orders`. Minimum order Rs 99. `checkout` is not idempotent: after a 5xx, check `get_orders` before any retry. `update_cart` **replaces entire cart** — must read, backup, price, then restore.
- Zepto (VERIFIED): `search_products`, `search_multiple_products`, `get_product_details`, `get_past_order_items` (mandatory first), `get_user_details`, `update_user_name`, `get_location_serviceability`, `list_saved_addresses`, `add_saved_address`, `select_saved_address`, `view_cart`, `update_cart`, `get_payment_methods`, `create_order`, `create_online_payment_order`, `check_payment_status`, `create_wallet_order`, `create_upi_reserve_pay_order`, `get_order_detail`, `list_order_history`. Minimum order unknown. Requires address before search. `get_past_order_items` must be called first in every session.
- Zepto allows `http://localhost/callback` and `http://127.0.0.1/callback` as redirect URIs. Use `--callback-path /callback --bind-host 127.0.0.1` with mcp-remote.

## State
No database. One small JSON file, excluded from git: preferred app, handled update ids, pending approval, last order fingerprint. Platform order history is read live.

## Proposed layout
```
src/tolmol/{server,adapters,core,agent,bot}/
tests/{unit,fixtures}/
evals/
```
