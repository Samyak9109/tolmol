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

## Zepto MCP (VERIFY: https://mcp.zepto.co.in/mcp)

### Read-only tools (v1)
| Tool | Input | Output | Notes |
|---|---|---|---|
| search_products | query (string), pageNumber (number, default 0) | Product list | Single product search |
| search_multiple_products | queries (string[]), pageNumber (number, default 0) | Grouped product lists | Multiple products at once |
| get_product_details | product_variant_id (string) | Detailed product info | Ratings, specs, seller info |
| get_past_order_items | (none) | Past order items | **Mandatory first call** |
| get_user_details | (none) | User profile | Registration status |
| get_location_serviceability | latitude, longitude | Store info | Serviceability check |

### Cart & address (v1, read/write)
| Tool | Input | Output | Notes |
|---|---|---|---|
| view_cart | (none) | Cart items | |
| update_cart | deviceId, cartItems[], replaceCart? | Updated cart | deviceId = session fallback |
| list_saved_addresses | (none) | Address list | |
| select_saved_address | addressId | Selected address | Sets store context |
| add_saved_address | type, name, flatDetails, buildingName, latitude, longitude, formattedAddress, shortAddress, contactName?, contactNumber?, floor?, buildingType? | Saved address | Required for Indian users |

### Order (v2+)
| Tool | Input | Output | Notes |
|---|---|---|---|
| get_payment_methods | (none) | Payment options | Call before ordering |
| create_order | confirmOrder?, riderTip?, userAddressId?, useZeptoCash? | COD order | confirmOrder=false for preview |
| create_online_payment_order | confirmOrder?, riderTip?, userAddressId?, useZeptoCash? | Online order + payment link | Must call check_payment_status after |
| check_payment_status | orderId, poll? | Payment status | poll=true only when instructed |
| create_wallet_order | confirmOrder?, riderTip?, userAddressId? | Wallet order | Wallet must cover total |
| create_upi_reserve_pay_order | confirmOrder?, riderTip?, userAddressId?, useZeptoCash? | UPI Reserve Pay order | Must call check_payment_status after |
| get_order_detail | orderId | Order details | Items, pricing, delivery |
| list_order_history | limit?, pageNumber? | Past orders | |

Rules
- Every tool validates its input and returns a structured error, never a raw platform error.
- Every result carries the platform name.
- `checkout` accepts no items or price. It acts only on a stored request that the user approved through the bot.
- There is deliberately no `approve` tool. The model cannot approve.
- **Zepto: get_past_order_items must be called first** before any search.
- **Zepto: get_user_details + update_user_name** required for unregistered users.
- **Zepto: Address required** before shopping (list_saved_addresses → select or add_saved_address).
