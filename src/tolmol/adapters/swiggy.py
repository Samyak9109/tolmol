"""Swiggy Instamart MCP adapter - placeholder for when access is available."""

from typing import List, Optional, Dict, Any
from src.tolmol.core.models import Product, Quote, QuoteLine
from src.tolmol.core.matching import validate_qty, validate_total
import logging

logger = logging.getLogger(__name__)


def parse_swiggy_product(raw: Dict[str, Any]) -> Product:
    """Convert Swiggy search result to Product.
    Lets Product validation enforce constraints; raises ValueError on invalid data.
    """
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
    """Parse multiple products, skipping invalid ones with logging."""
    results = []
    for i, raw in enumerate(raw_list):
        try:
            results.append(parse_swiggy_product(raw))
        except ValueError as e:
            logger.warning(f"Skipping invalid Swiggy product at index {i}: {e}")
    return results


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