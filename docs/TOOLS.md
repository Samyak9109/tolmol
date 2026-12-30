# Tolmol MCP tool contract (draft)

| Tool | Input | Output | Side effect | Version |
|---|---|---|---|---|
| search_products | query | Product[] per platform, errors | none | v1 |
| compare_basket | items[{query, qty}] | Quote[] plus picks | may touch cart, only with consent | v1 |
| build_cart | platform, lines | Quote, approval_request_id | replaces cart | v2 |
| get_payment_options | platform | options | none | v2 |
| checkout | approval_request_id | order status | places order | v2 |
| order_status | platform, order_id | status | none | v2 |
| get_history | platform | past items | none | v3 |

Rules
- Every tool validates its input and returns a structured error, never a raw platform error.
- Every result carries the platform name.
- `checkout` accepts no items or price. It acts only on a stored request that the user approved through the bot.
- There is deliberately no `approve` tool. The model cannot approve.
