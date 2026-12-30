# Checkout Failure Scenarios (M6)

> Written by owner per ROADMAP: "failure scenarios before any code"

---

## 1. Payment Succeeds, Confirmation Fails (5xx)

**Situation:** Payment gateway returns success, but the platform's `/checkout` endpoint returns 5xx (server error, timeout, network blip).

**Expected behavior:**
- Do NOT retry checkout blindly
- Call `get_orders` to check if order was actually placed
- If order exists in platform: tell user "Order confirmed, check your app"
- If order does NOT exist: tell user "Payment succeeded but confirmation failed — check your app and UPI history before trying again"
- Never auto-retry; let user decide

**Why it matters:** Double-charge risk. User sees payment debited but no order confirmation.

---

## 2. Payment Fails, User Sees Success

**Situation:** User completes UPI payment, but payment gateway later reports failure (insufficient funds, timeout, bank decline). Platform may show "pending" or "failed".

**Expected behavior:**
- After `checkout`, ALWAYS call `check_payment_status` with the returned `orderId`
- If status = `FAILED`/`CANCELLED`: tell user "Payment failed — order not placed, amount will be refunded"
- If status = `PENDING`: poll until terminal state (max 2 min), then check again
- Only confirm order when status = `SUCCESS`

**Why it matters:** User thinks they ordered, but payment never settled. Food never arrives.

---

## 3. Cart Modified Between Approval and Checkout

**Situation:** User approves a specific cart (items, quantities, total). Before they click checkout, something changes the cart (another device, platform auto-update, race condition).

**Expected behavior:**
- Approval is bound to exact: platform, item IDs, quantities, total paise
- At checkout: recalculate total from current cart
- If current total ≠ approved total: REJECT checkout, tell user "Cart changed — please re-approve"
- If items changed (added/removed/quantity): REJECT, same message

**Why it matters:** User approves ₹1500, cart silently becomes ₹1800.

---

## 4. Platform Returns Unknown State

**Situation:** `checkout` returns neither success nor clear failure — maybe empty response, malformed JSON, or a state code not in docs.

**Expected behavior:**
- Treat as UNKNOWN, not failure
- Do NOT retry
- Call `get_orders` to check if order exists
- Tell user: "We couldn't confirm your order. Please check your app and UPI history. Do not pay again."
- Log full response for debugging

**Why it matters:** Retrying unknown state = potential double orders. User must verify manually.

---

## 5. Approval Expires (10 min) Before Checkout

**Situation:** User approves, gets distracted, comes back 15 minutes later and clicks checkout.

**Expected behavior:**
- Approval stored with timestamp + 10 min TTL
- At checkout: check `now > approval.expires_at`
- If expired: REJECT, tell user "Approval expired — please re-approve"
- Delete expired approval (cleanup)

**Why it matters:** Price may have changed; approval must be fresh.

---

## 6. Price Changes After Approval

**Situation:** Platform changes price between user approval and checkout (flash sale ends, dynamic pricing).

**Expected behavior:**
- Same as Scenario 3: approval bound to exact total
- If price changed → total differs → REJECT at checkout
- Tell user: "Price changed — approval void, please re-approve"

**Why it matters:** User approved ₹1500, now ₹1600 without knowing.

---

## 7. Partial Fulfillment (Items Out of Stock)

**Situation:** User orders 5 items. At checkout/packing, 2 items are OOS. Platform may: (a) remove OOS items and charge less, (b) cancel entire order, (c) substitute (not allowed per PRD).

**Expected behavior:**
- PRD says: "Never substitute silently"
- If platform supports partial: show user what was fulfilled vs missing
- If platform cancels: tell user "Order cancelled — some items unavailable"
- If platform removes items: show new total, ask if acceptable (but approval was for original total...)

**Design decision:** For v2 (one platform), follow platform's behavior but ALWAYS inform user exactly what happened. Never hide missing items.

---

## 8. Network Failure During Checkout

**Situation:** User clicks approve, request sent, but response never arrives (timeout, DNS, mobile signal loss).

**Expected behavior:**
- Client (bot) times out after 30s
- Bot tells user: "Request timed out — we don't know if it went through. Please check your app and UPI history. Do not pay again."
- Do NOT auto-retry
- Log the timeout with full context

**Why it matters:** User might retry and double-order. Unknown state = manual verification required.

---

## 9. Checkout Without Approval

**Situation:** Malicious/buggy client calls `checkout` directly, bypassing approval flow.

**Expected behavior:**
- `checkout` requires valid `approval_request_id`
- Server validates: approval exists, not expired, matches user, matches platform, matches items/total
- If invalid/missing: return structured error "Approval required"
- No approval = no checkout, period

**Why it matters:** Core safety invariant — LLM never approves, only code does.

---

## 10. Checkout with Expired Approval

**Situation:** Approval existed but TTL passed (10 min). User or attacker tries to use it.

**Expected behavior:**
- Server checks `approval.expires_at < now`
- If expired: return error "Approval expired — please re-approve"
- Delete expired approval (cleanup)
- Treat same as Scenario 5

---

## Cross-Cutting Principles

| Principle | Application |
|-----------|-------------|
| **Never retry unknown state** | Scenarios 1, 4, 8 — always check `get_orders` first |
| **Approval is immutable** | Scenarios 3, 5, 6, 10 — bound to exact platform, items, total, expiry |
| **User decides, code enforces** | Scenarios 1, 4, 7, 8 — code validates, user verifies |
| **No silent changes** | Scenario 7 — never hide missing/substituted items |
| **Defense in depth** | Validation at bot (pre-check) AND server (authoritative) |

---

## Implementation Notes for M6

- **v2 scope:** One platform first (Zepto — Swiggy MCP 403)
- **Approval flow:** Telegram inline button → stores approval → `/checkout` validates
- **Safety metrics target:** 0 unapproved orders, 0 duplicate orders, 0 limit violations on fixtures
- **Real order test:** One small order (₹50–100) placed by owner after fixture tests pass

---

*Owner: update this doc as scenarios evolve. Every change = decision log entry.*