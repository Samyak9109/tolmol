# Roadmap

Finish each milestone's "Done when" before the next. Run the decision protocol throughout.

## M0: Gate (terms and access)
- Ask Swiggy (builders@swiggy.in) whether a personal, open-source comparison tool is allowed.
- Read Zepto's terms.
- **Owner writes:** the email, in their own words.
- **Done when:** the answers are recorded in DECISIONS.md. If comparison is not allowed, stop and re-scope (for example one platform: smart reorder with approval).
- While waiting: M1 on Zepto only.

## M1: Connect and look
- Log in to each permitted MCP, list tools, run one read-only search, save sanitised responses.
- **Owner writes:** a table of response fields: price, pack size, rating, rating count.
- **Done when:** ratings question is answered and TOOLS.md and ARCHITECTURE.md are updated.

## M2: Core logic, no LLM
- Product and Quote models, adapters on fixtures, matching rules, ranking, limits.
- **Owner writes:** the ranking function and its tests.
- **Done when:** unit tests pass.

## M3: MCP server and agent
- `search_products`, `compare_basket`, LLM parsing.
- **Owner writes:** one tool's input validation.
- **Done when:** a typed request returns a correct comparison in a terminal.

## M4: Telegram
- Allowlist, duplicate-message handling, timeouts.
- **Owner writes:** the allowlist check and its test.
- **Done when:** v1 works from the phone.

## M5: Evals
- Build the test set and report metrics.
- **Owner writes:** at least 50 labels.
- **Done when:** baseline numbers are in the README.

## M6: Checkout (v2, only after M5)
- One platform, approval button, caps, unknown-state handling.
- **Owner writes:** failure scenarios before any code.
- **Done when:** all safety metrics are 0 on fixtures, then one small real order placed by the owner.
