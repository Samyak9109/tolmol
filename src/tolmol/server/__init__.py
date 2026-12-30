"""Tolmol MCP Server - exposes search_products and compare_basket tools."""

from mcp.server.mcpserver import MCPServer
from mcp.types import TextContent
from src.tolmol.adapters.zepto import parse_zepto_products
from src.tolmol.adapters.swiggy import parse_swiggy_products
from src.tolmol.core.matching import match_products, rank_quotes, pick_cheapest, pick_best_value, validate_qty
from src.tolmol.core.models import Quote, QuoteLine
from typing import List, Dict, Any
import json
import os
import re

# Create MCP server
mcp = MCPServer(name="tolmol", version="0.1.0")

# Load fixtures for testing (replace with real MCP calls in production)
FIXTURE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "tests", "fixtures")

# Valid query characters for fixture filename safety
QUERY_SAFE_PATTERN = re.compile(r"^[a-zA-Z0-9_\- ]+$")

def sanitize_query(query: str) -> str:
    """Sanitize query for use in fixture filename.
    Only allows alphanumeric, space, underscore, hyphen.
    """
    if not QUERY_SAFE_PATTERN.match(query):
        # Replace unsafe chars with underscore
        return re.sub(r"[^a-zA-Z0-9_\- ]", "_", query)
    return query

def load_fixture(filename: str) -> List[Dict[str, Any]]:
    path = os.path.join(FIXTURE_DIR, filename)
    # Prevent path traversal
    if not os.path.realpath(path).startswith(os.path.realpath(FIXTURE_DIR)):
        return []
    if not os.path.exists(path):
        return []
    with open(path) as f:
        data = json.load(f)
        return data  # type: ignore[no-any-return]


@mcp.tool()
def search_products(query: str) -> List[TextContent]:
    """Search both Zepto and Swiggy for a product. Returns unified results."""
    # Zepto
    zepto_raw = load_fixture(f"zepto_search_{query.lower().replace(' ', '_')}.json")
    if not zepto_raw:
        # Fallback: try generic milk fixture
        zepto_raw = load_fixture("zepto_search_milk.json")
    zepto_products = parse_zepto_products(zepto_raw)

    # Swiggy
    swiggy_raw = load_fixture(f"swiggy_search_{query.lower().replace(' ', '_')}.json")
    if not swiggy_raw:
        swiggy_raw = load_fixture("swiggy_search_milk.json")
    swiggy_products = parse_swiggy_products(swiggy_raw)

    # Match
    matches = match_products(zepto_products, swiggy_products)

    # Format output
    results = []
    for zp, sp, match_type in matches:
        if zp:
            results.append({
                "platform": "zepto",
                "name": zp.name,
                "brand": zp.brand,
                "pack_size": zp.pack_size,
                "price_paise": zp.price_paise,
                "rating": zp.rating,
                "rating_count": zp.rating_count,
                "in_stock": zp.in_stock,
                "match_type": match_type,
            })
        if sp and not zp:  # unmatched swiggy
            results.append({
                "platform": "swiggy",
                "name": sp.name,
                "brand": sp.brand,
                "pack_size": sp.pack_size,
                "price_paise": sp.price_paise,
                "rating": sp.rating,
                "rating_count": sp.rating_count,
                "in_stock": sp.in_stock,
                "match_type": match_type,
            })

    return [TextContent(type="text", text=json.dumps(results, indent=2))]


@mcp.tool()
def compare_basket(items_json: str) -> List[TextContent]:
    """Compare a basket across platforms.
    Input: JSON string of [{"query": "milk", "qty": 1}, ...]
    Returns comparison with cheapest and best value picks.
    """
    try:
        items = json.loads(items_json)
    except json.JSONDecodeError:
        return [TextContent(type="text", text=json.dumps({"error": "Invalid JSON"}))]

    # Validate items
    if not isinstance(items, list):
        return [TextContent(type="text", text=json.dumps({"error": "Items must be a list"}))]

    # For each item, search both platforms
    all_zepto = []
    all_swiggy = []

    for item in items:
        if not isinstance(item, dict):
            continue
        query = item.get("query", "")
        qty_raw = item.get("qty", 1)
        # Validate qty
        ok, err = validate_qty(qty_raw)
        if not ok:
            return [TextContent(type="text", text=json.dumps({"error": f"Invalid quantity for '{query}': {err}"}))]
        qty = qty_raw

        zepto_raw = load_fixture(f"zepto_search_{sanitize_query(query).lower().replace(' ', '_')}.json")
        if not zepto_raw:
            zepto_raw = load_fixture("zepto_search_milk.json")
        zepto_products = parse_zepto_products(zepto_raw)
        all_zepto.extend(zepto_products)

        swiggy_raw = load_fixture(f"swiggy_search_{sanitize_query(query).lower().replace(' ', '_')}.json")
        if not swiggy_raw:
            swiggy_raw = load_fixture("swiggy_search_milk.json")
        swiggy_products = parse_swiggy_products(swiggy_raw)
        all_swiggy.extend(swiggy_products)

    # Match products
    matches = match_products(all_zepto, all_swiggy)

    # Build separate quantity dicts per platform using matched pairs
    zepto_quantities: Dict[str, int] = {}
    swiggy_quantities: Dict[str, int] = {}

    for item in items:
        query = item.get("query", "")
        qty = item.get("qty", 1)
        ok, err = validate_qty(qty)
        if not ok:
            continue

        # Use matched pairs from match_products
        for zp, sp, _ in matches:
            if zp and query.lower() in zp.name.lower():
                pvid = zp.platform_ids.get("product_variant_id")
                if pvid:
                    zepto_quantities[pvid] = qty
            if sp and query.lower() in sp.name.lower():
                pid = sp.platform_ids.get("product_id")
                if pid:
                    swiggy_quantities[pid] = qty

    # Build Zepto quote
    zepto_matched = [zp for zp, _, _ in matches if zp]
    from src.tolmol.adapters.zepto import build_zepto_quote
    try:
        zepto_quote = build_zepto_quote(zepto_matched, zepto_quantities, fees_paise=5000)  # Rs 50 fees
    except Exception as e:
        zepto_quote = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=0, error=str(e))

    # Build Swiggy quote
    swiggy_matched = [sp for _, sp, _ in matches if sp]
    from src.tolmol.adapters.swiggy import build_swiggy_quote
    try:
        swiggy_quote = build_swiggy_quote(swiggy_matched, swiggy_quantities, fees_paise=5000)
    except Exception as e:
        swiggy_quote = Quote(platform="swiggy", lines=[], fees_paise=0, total_paise=0, error=str(e))

    quotes = [zepto_quote, swiggy_quote]
    ranked = rank_quotes(quotes)
    cheapest = pick_cheapest(quotes)
    best_value = pick_best_value(quotes)

    output = {
        "quotes": [
            {
                "platform": q.platform,
                "lines": [
                    {
                        "name": line.product.name,
                        "pack_size": line.product.pack_size,
                        "qty": line.quantity,
                        "line_total_paise": line.line_total_paise,
                    }
                    for line in q.lines
                ],
                "fees_paise": q.fees_paise,
                "total_paise": q.total_paise,
                "error": q.error,
            }
            for q in ranked
        ],
        "picks": {
            "cheapest": {"platform": cheapest.platform, "total_paise": cheapest.total_paise} if cheapest else None,
            "best_value": {"platform": best_value.platform, "total_paise": best_value.total_paise} if best_value else None,
        }
    }

    return [TextContent(type="text", text=json.dumps(output, indent=2))]


if __name__ == "__main__":
    import anyio

    async def main() -> None:
        await mcp.run_stdio_async()

    anyio.run(main)