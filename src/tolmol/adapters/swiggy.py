"""Swiggy Instamart MCP adapter - placeholder for when access is available."""

from typing import List, Optional, Dict, Any
from src.tolmol.core.models import Product, Quote, QuoteLine
from src.tolmol.core.matching import validate_qty, validate_total


def parse_swiggy_product(raw: Dict[str, Any]) -> Product:
    """Convert Swiggy search result to Product with validation."""
    price = raw.get("price_paise", 0)
    if price < 0:
        price = 0

    rating = raw.get("rating")
    if rating is not None and (rating < 0 or rating > 5):
        rating = None

    rating_count = raw.get("rating_count")
    if rating_count is not None and rating_count < 0:
        rating_count = None

    in_stock = raw.get("in_stock", True)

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
        price_paise=price,
        rating=rating,
        rating_count=rating_count,
        in_stock=in_stock,
    )


def parse_swiggy_products(raw_list: List[Dict[str, Any]]) -> List[Product]:
    return [parse_swiggy_product(p) for p in raw_list]


def build_swiggy_quote(
    matched_products: List[Product],
    quantities: Dict[str, int],
    fees_paise: int = 0,
    eta_minutes: Optional[int] = None,
) -> Quote:
    """Build a Quote from matched products and quantities with validation."""
    lines = []
    total = 0

    for product in matched_products:
        pid = product.platform_ids.get("product_id")
        if not pid:
            raise ValueError(f"Product missing product_id: {product.name}")

        qty = quantities.get(pid, 1)
        ok, err = validate_qty(qty)
        if not ok:
            raise ValueError(f"Quantity validation failed for {product.name}: {err}")

        line_total = product.price_paise * qty
        lines.append(QuoteLine(product=product, quantity=qty, line_total_paise=line_total))
        total += line_total

    total_with_fees = total + fees_paise
    ok, err = validate_total(total_with_fees)
    if not ok:
        raise ValueError(f"Total validation failed: {err}")

    return Quote(
        platform="swiggy",
        lines=lines,
        fees_paise=fees_paise,
        total_paise=total_with_fees,
        eta_minutes=eta_minutes,
    )


# --- Fixtures placeholder ---
# tests/fixtures/swiggy_search_milk.json will contain real response when access available