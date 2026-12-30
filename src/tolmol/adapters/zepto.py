"""Zepto MCP adapter - converts Zepto responses to unified models."""

from typing import List, Optional, Dict, Any
from src.tolmol.core.models import Product, Quote, QuoteLine
from src.tolmol.core.matching import validate_qty, validate_total


def parse_zepto_product(raw: Dict[str, Any]) -> Product:
    """Convert Zepto search result to Product with validation."""
    # Extract and validate fields
    price = raw.get("price", 0)
    if price < 0:
        price = 0

    rating = raw.get("rating")
    if rating is not None and (rating < 0 or rating > 5):
        rating = None  # Clamp invalid rating

    rating_count = raw.get("rating_count")
    if rating_count is not None and rating_count < 0:
        rating_count = None

    available_qty = raw.get("available_quantity", 0)
    if available_qty < 0:
        available_qty = 0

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
        price_paise=price,
        rating=rating,
        rating_count=rating_count,
        in_stock=available_qty > 0,
    )


def parse_zepto_products(raw_list: List[Dict[str, Any]]) -> List[Product]:
    return [parse_zepto_product(p) for p in raw_list]


def build_zepto_quote(
    matched_products: List[Product],
    quantities: Dict[str, int],  # keyed by product_variant_id
    fees_paise: int = 0,
    eta_minutes: Optional[int] = None,
) -> Quote:
    """Build a Quote from matched products and quantities with validation."""
    lines = []
    total = 0

    for product in matched_products:
        pvid = product.platform_ids.get("product_variant_id")
        if not pvid:
            raise ValueError(f"Product missing product_variant_id: {product.name}")

        qty = quantities.get(pvid, 1)
        # Validate quantity limit
        ok, err = validate_qty(qty)
        if not ok:
            raise ValueError(f"Quantity validation failed for {product.name}: {err}")

        line_total = product.price_paise * qty
        lines.append(QuoteLine(product=product, quantity=qty, line_total_paise=line_total))
        total += line_total

    # Validate total
    total_with_fees = total + fees_paise
    ok, err = validate_total(total_with_fees)
    if not ok:
        raise ValueError(f"Total validation failed: {err}")

    return Quote(
        platform="zepto",
        lines=lines,
        fees_paise=fees_paise,
        total_paise=total_with_fees,
        eta_minutes=eta_minutes,
    )


# --- Fixtures placeholder ---
# tests/fixtures/zepto_search_milk.json will contain real response