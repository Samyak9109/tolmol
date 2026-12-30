"""Zepto MCP adapter - converts Zepto responses to unified models."""

from typing import List, Optional, Dict, Any
from src.tolmol.core.models import Product, Quote, QuoteLine


def parse_zepto_product(raw: Dict[str, Any]) -> Product:
    """Convert Zepto search result to Product."""
    # Zepto fields from search_products response (to be filled from real fixture)
    return Product(
        platform="zepto",
        platform_ids={
            "product_variant_id": raw.get("product_variant_id"),
            "store_product_id": raw.get("store_product_id"),
        },
        name=raw.get("name", ""),
        brand=raw.get("brand", ""),
        pack_size=raw.get("pack_size", ""),
        unit=raw.get("unit", ""),
        variant=raw.get("variant"),
        price_paise=raw.get("price", 0),  # already in paise
        rating=raw.get("rating"),
        rating_count=raw.get("rating_count"),
        in_stock=raw.get("available_quantity", 0) > 0,
    )


def parse_zepto_products(raw_list: List[Dict[str, Any]]) -> List[Product]:
    return [parse_zepto_product(p) for p in raw_list]


def build_zepto_quote(
    matched_products: List[Product],
    quantities: Dict[str, int],  # keyed by product_variant_id
    fees_paise: int = 0,
    eta_minutes: Optional[int] = None,
) -> Quote:
    """Build a Quote from matched products and quantities."""
    lines = []
    total = 0
    for product in matched_products:
        qty = quantities.get(product.platform_ids.get("product_variant_id", ""), 1)
        line_total = product.price_paise * qty
        lines.append(QuoteLine(product=product, quantity=qty, line_total_paise=line_total))
        total += line_total

    return Quote(
        platform="zepto",
        lines=lines,
        fees_paise=fees_paise,
        total_paise=total + fees_paise,
        eta_minutes=eta_minutes,
    )


# --- Fixtures placeholder ---
# tests/fixtures/zepto_search_milk.json will contain real response