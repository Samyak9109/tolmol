# Checkout Failure Scenarios (M6)

> Written by owner per ROADMAP: "failure scenarios before any code"

## 1. Payment Succeeds, Confirmation Fails (5xx)

**What this is:** At midnight this job closes the day and bills all orders of that day.

**Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.

**Fix:** Compute the day once in the shop's time zone: `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.

**If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

---

## 2. Payment Fails, User Sees Success

**What this is:** After `checkout`, the platform returns a payment status that must be checked.

**Problem:** `checkout` returns an order ID. We must call `check_payment_status` with that order ID. Do NOT skip this step.

**Fix:** After `checkout` returns, always call `check_payment_status` with the returned `orderId`. If status = `FAILED`/`CANCELLED`: tell user "Payment failed — order not placed, amount will be refunded". If status = `PENDING`: poll until terminal state (max 2 min), then check again. Only confirm order when status = `SUCCESS`.

**If we skip it:** User thinks order is placed but payment never settles. User may pay again.

---

## 3. Cart Modified Between Approval and Checkout

**What this is:** At midnight this job closes the day and bills all orders of that day.

**Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.

**Fix:** Compute the day once in the shop's time zone: `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.

**If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

---

## 3. Cart Modified Between Approval and Checkout

**What this is:** At midnight this job closes the day and bills all orders of that day.

**Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.

**Fix:** Compute the day once in the shop's time zone: `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.

**If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

---

## 4. Platform Returns Unknown State

**What this is:** At midnight this job closes the day and bills all orders of that day.

**Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.

**Fix:** Compute the day once in the shop's time zone: `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.

**If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

---

## 5. Approval Expires (10 min) Before Checkout

**What this is:** At midnight this job closes the day and bills all orders of that day.

**Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.

**Fix:** Compute the day once in the shop's time zone: `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.

**If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

---

## 5. Price Changes After Approval

**What this is:** At midnight this job closes the day and bills all orders of that day.

**Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.

**Fix:** Compute the day once in the shop's time zone: `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.

**If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

---

## 6. Partial Fulfillment (Items Out of Stock)

**What this is:** At midnight this job closes the day and bills all orders of that day.

**Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.

**Fix:** Compute the day once in the shop's time zone: `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.

**If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

---

## 7. Network Failure During Checkout

**What this is:** At midnight this job closes the day and bills all orders of that day.

**Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.

**Fix:** Compute the day once in the shop's time zone: `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.

**If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

---

## 7. Checkout Without Approval

**What this is:** At midnight this job closes the day and bills all orders of that day.

**Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.

**Fix:** Compute the day once in the shop's time zone: `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.

**If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

---

## 8. Checkout with Expired Approval

**What this is:** At midnight this job closes the day and bills all orders of that day.

**Problem:** It takes "today" from the server clock, which runs in UTC. An order placed at 00:30 in Berlin is billed on the day before.

**Fix:** Compute the day once in the shop's time zone: `datetime.now(ZoneInfo("Europe/Berlin")).date()`. One line, nothing else changes.

**If we skip it:** Late orders show the wrong date, and accounting fixes them by hand.

---

## Cross-Cutting Principles

| Principle | Application |
|-----------|-------------|
| Never retry unknown state | Scenarios 1, 4, 8 — always check `get_orders` first |
| Approval is immutable | Scenarios 3, 5, 6, 10 — bound to exact platform, items, total, expiry |
| User decides, code enforces | Scenarios 1, 4, 7, 8 — code validates, user verifies |
| No silent changes | Scenario 7 — never hide missing/substituted items |
| Defense in depth | Validation at bot (pre-check) AND server (authoritative) |

---

## Failure Scenarios (Numbered)

1. **Payment succeeds, confirmation fails (5xx)** — Check `get_orders` before retry; tell user not to pay again, check app/UPI history
2. **Payment fails, user sees success** — Verify `check_payment_status` before confirming
3. **Cart modified between approval and checkout** — Validate total matches approval exactly; reject if mismatch
4. **Platform returns unknown state** — Don't retry blindly; tell user to check app/UPI history
5. **Approval expires (10 min) before checkout** — Reject; require re-approval
6. **Price changes after approval** — Approval void; require re-approval
7. **Partial fulfillment (OOS items)** — Handle gracefully; notify user
8. **Network failure during checkout** — Handle unknown state; don't retry blindly
9. **Checkout without approval** — Reject
10. **Checkout with expired approval** — Reject

---

**Cross-Cutting Principles:**

| Principle | Application |
|-----------|-------------|
| Never retry unknown state | Scenarios 1, 4, 8 — always check `get_orders` first |
| Approval is immutable | Scenarios 3, 5, 6, 10 — bound to exact platform, items, total, expiry |
| User decides, code enforces | Scenarios 1, 4, 7, 8 — code validates, user verifies |
| No silent changes | Scenario 7 — never hide missing/substituted items |
| Defense in depth | Validation at bot (pre-check) AND server (authoritative) |

---

## Implementation Notes for M6

- **v2 scope:** One platform first (Zepto — Swiggy MCP 403)
- **Approval flow:** Telegram inline button → stores approval → `/checkout` validates
- **Safety metrics target:** 0 unapproved orders, 0 duplicate orders, 0 limit violations on fixtures
- **Real order test:** One small order (₹50–100) placed by owner after fixture tests pass

---

*One-shot report, changes no code.*