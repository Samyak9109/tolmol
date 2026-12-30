# Product requirements

## Product
**Tolmol**: ask for groceries in chat, get a comparison across quick-commerce apps, using your own accounts.

## Problem
To find the best option you open several apps, repeat the same search, add up fees, and try to remember what you bought before.

## User
Phase 1: the owner only. Later: open source, self-hosted. Each host needs their own platform access.

## Goals
- One chat message returns a comparable result from each platform.
- Totals are correct, including fees.
- Past orders inform suggestions.
- Nothing is ordered or paid without explicit approval.

## Versions
| Version | Scope |
|---|---|
| v1 | Zepto + Swiggy Instamart search and compare, Telegram, no checkout |
| v2 | Cart and checkout with approval, one platform first |
| v3 | Order history, preferred app, ratings |

## Out of scope for now
WhatsApp, Blinkit, BigBasket, offers and coupons, bank card discounts, web search, multi-agent design, database, bulk orders.

## Product rules
| Rule | Value |
|---|---|
| Max quantity per item | 5. Above this, send the user to the platform app |
| Max order value | Rs 2,000 |
| Good rating | 3.7 or more (adjusted score) |
| No rating | Show "not rated", user decides |
| Missing item | Say which app has it and which does not. Never substitute silently |
| Stock below request | Say so, offer alternatives. Never change quantity silently |
| Slow platform | Wait up to 30 s, then send the rest and mark "no response" |
| Platform down | Say so, continue with the others |
| Preferred app | Asked at setup. Breaks ties; other options still shown |
| Repeat of last order | Ask whether it is intentional |
| Price changed after approval | Approval is void. Ask again |
| Session idle | Expires after 24 h |
| Pending approval | Expires after 10 min |

## Picks shown
- **Cheapest**: lowest total. Label it if low rated or not rated.
- **Best value**: lowest total among items rated 3.7 or more. Omit if ratings are unavailable.

## Split orders (after v1)
Compare `cart A + fees A + cart B + fees B` against the best single app. Suggest a split only if it saves a meaningful amount (proposal: Rs 30, not yet decided). Respect each app's minimum order.

## Open risks
1. **Terms.** Swiggy's builder rules forbid "aggregation layers that hide Swiggy's brand or confuse users" and using the APIs for "competitive intelligence or benchmarking". A comparison tool may fall foul of this. Ask Swiggy in writing before building on it. Zepto's terms have not been reviewed.
2. **Access.** Swiggy production access is reviewed and invite based. Zepto allows only listed OAuth redirect URIs.
3. **Ratings.** Official search results are not documented to include ratings. Best value depends on this.
4. **Competition.** Price comparison tools already exist (for example Smartprix, Quick Compare). The difference here is chat, your own order history, and a safe approval flow. Do not claim comparison itself is new.
