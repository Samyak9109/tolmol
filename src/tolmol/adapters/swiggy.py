"""Swiggy Instamart MCP adapter - placeholder for when access is available."""

from typing import List, Optional, Dict, Any
from src.tolmol.core.models import Product, Quote, QuoteLine


def parse_swiggy_product(raw: Dict[str, Any]) -> Product:
    """Convert Swiggy search result to Product."""
    # Swiggy fields (VERIFY from real response when access available)
    return Product(
        platform="swiggy",
        platform_ids={
            "product_id": raw.get("product_id"),
            "variant_id": raw.get("variant_id"),
        },
        name=raw.get("name", ""),
        brand=raw.get("brand", ""),
        pack_size=raw.get("pack_size", ""),
        unit=raw.get("unit", ""),
        variant=raw.get("variant"),
        price_paise=raw.get("price_paise", 0),
        rating=raw.get("rating"),
        rating_count=raw.get("rating_count"),
        in_stock=raw.get("in_stock", True),
    )


def parse_swiggy_products(raw_list: List[Dict[str, Any]]) -> List[Product]:
    return [parse_swiggy_product(p) for p in raw_list]


def build_swiggy_quote(
    matched_products: List[Product],
    quantities: Dict[str, int],
    fees_paise: int = 0,
    eta_minutes: Optional[int] = None,
) -> Quote:
    lines = []
    total = 0
    for product in matched_products:
        qty = quantities.get(product.platform_ids.get("product_id", ""), 1)
        line_total = product.price_paise * qty
        lines.append(QuoteLine(product=product, quantity=qty, line_total_paise=line_total))
        total += line_total

    return Quote(
        platform="swiggy",
        lines=lines,
        fees_paise=fees_paise,
        total_paise=total + fees_paise,
        eta_minutes=eta_minutes,
    )


# --- Fixtures placeholder ---
# tests/fixtures/swiggy_search_milk.json will contain real response when access available