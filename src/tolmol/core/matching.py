"""Product matching and ranking logic."""

from typing import List, Optional, Tuple
from src.tolmol.core.models import Product, Quote, QuoteLine, MAX_QTY_PER_ITEM, MAX_ORDER_VALUE_PAISE, MIN_RATING_GOOD


# Guardrail: max products to prevent O(n*m) explosion
MAX_PRODUCTS_PER_PLATFORM = 1000


def normalize_name(name: str) -> str:
    """Normalize product name for comparison."""
    import re
    # Lowercase, remove extra spaces, remove special chars
    name = name.lower().strip()
    name = re.sub(r"[^\w\s]", " ", name)
    name = re.sub(r"\s+", " ", name)
    return name


def extract_brand_size_variant(name: str) -> Tuple[str, str, str]:
    """Extract brand, pack_size, variant from product name.
    Returns (brand, pack_size, variant) - all normalized.
    """
    # This is a simplified heuristic; real implementation would use known brands list
    parts = normalize_name(name).split()
    if not parts:
        return ("", "", "")
    # First word often brand
    brand = parts[0]
    pack_size = ""
    variant = ""
    # Look for pack size patterns
    import re
    for part in parts:
        if re.match(r"[\d.]+\s*(g|kg|ml|l|pcs?)", part):
            pack_size = part
            break
    # Rest could be variant
    remaining = [p for p in parts if p not in (brand, pack_size)]
    variant = " ".join(remaining) if remaining else ""
    return (brand, pack_size, variant)


def are_same_item(p1: Product, p2: Product) -> bool:
    """Rule 1: Same brand, pack size and variant = same item."""
    b1, s1, v1 = extract_brand_size_variant(p1.name)
    b2, s2, v2 = extract_brand_size_variant(p2.name)
    return b1 == b2 and s1 == s2 and v1 == v2


def are_similar(p1: Product, p2: Product) -> bool:
    """Rule 2: Different brand, matching ingredients = similar.
    Simplified: same pack_size and unit, different brand.
    """
    b1, s1, v1 = extract_brand_size_variant(p1.name)
    b2, s2, v2 = extract_brand_size_variant(p2.name)
    if b1 == b2:
        return False
    return s1 == s2 and s1 != "" and p1.unit == p2.unit


def compare_price_per_unit(p1: Product, p2: Product) -> Optional[int]:
    """Rule 3: Different size - compare price per 100g/100ml.
    Returns: -1 if p1 cheaper per unit, 1 if p2 cheaper, 0 if equal, None if not comparable.
    """
    pp1 = p1.price_per_unit_paise
    pp2 = p2.price_per_unit_paise
    if pp1 is None or pp2 is None:
        return None
    if pp1 < pp2:
        return -1
    elif pp1 > pp2:
        return 1
    return 0


def match_products(zepto_products: List[Product], swiggy_products: List[Product]) -> List[Tuple[Optional[Product], Optional[Product], str]]:
    """Match products across platforms.
    Returns list of (zepto_product, swiggy_product, match_type) where match_type is:
    - "same": Rule 1
    - "similar": Rule 2
    - "different_size": Rule 3
    - "unmatched": no match found

    Guardrails:
    - Limits input sizes to MAX_PRODUCTS_PER_PLATFORM
    - Uses O(n*m) algorithm; for large lists consider indexing by normalized name
    """
    # Guardrail: truncate if too many products (with warning)
    truncated = False
    if len(zepto_products) > MAX_PRODUCTS_PER_PLATFORM:
        zepto_products = zepto_products[:MAX_PRODUCTS_PER_PLATFORM]
        truncated = True
    if len(swiggy_products) > MAX_PRODUCTS_PER_PLATFORM:
        swiggy_products = swiggy_products[:MAX_PRODUCTS_PER_PLATFORM]
        truncated = True

    matched: List[Tuple[Optional[Product], Optional[Product], str]] = []
    used_swiggy = set()

    for zp in zepto_products:
        best_match = None
        best_type = "unmatched"

        for i, sp in enumerate(swiggy_products):
            if i in used_swiggy:
                continue

            if are_same_item(zp, sp):
                best_match = sp
                best_type = "same"
                break
            elif are_similar(zp, sp):
                if best_type != "same":
                    best_match = sp
                    best_type = "similar"
            elif compare_price_per_unit(zp, sp) is not None:
                if best_type == "unmatched":
                    best_match = sp
                    best_type = "different_size"

        if best_match:
            used_swiggy.add(swiggy_products.index(best_match))
            matched.append((zp, best_match, best_type))
        else:
            matched.append((zp, None, "unmatched"))

    # Add unmatched Swiggy products
    for i, sp in enumerate(swiggy_products):
        if i not in used_swiggy:
            matched.append((None, sp, "unmatched"))

    return matched


# ----- Ranking -----
PRIOR_WEIGHT = 100  # m
CATEGORY_AVG_RATING = 4.0  # C


def adjusted_rating(product: Product) -> float:
    """Calculate adjusted rating using Bayesian average.
    score = (n*R + m*C) / (n + m)
    If no rating_count, return raw rating (unadjusted).
    If rating_count is 0, returns category average (prior only).
    """
    if product.rating is None:
        return 0.0
    if product.rating_count is None:
        return product.rating
    n = product.rating_count
    R = product.rating
    m = PRIOR_WEIGHT
    C = CATEGORY_AVG_RATING
    # n >= 0 guaranteed by Product validation
    return round((n * R + m * C) / (n + m), 2)


def is_good_rating(product: Product) -> bool:
    """Rule: good rating is 3.7 or more (adjusted score)."""
    if product.rating is None:
        return False
    adj = adjusted_rating(product)
    return adj >= MIN_RATING_GOOD


def rank_quotes(quotes: List[Quote]) -> List[Quote]:
    """Sort quotes: cheapest first, then best value among rated >= 3.7."""
    # Filter valid quotes
    valid = [q for q in quotes if q.error is None]
    # Sort by total_paise
    return sorted(valid, key=lambda q: q.total_paise)


def pick_cheapest(quotes: List[Quote]) -> Optional[Quote]:
    """Cheapest quote."""
    ranked = rank_quotes(quotes)
    return ranked[0] if ranked else None


def pick_best_value(quotes: List[Quote]) -> Optional[Quote]:
    """Best value: lowest total among items rated 3.7+ (adjusted).
    Requires ALL products in quote to have good ratings.
    """
    ranked = rank_quotes(quotes)
    for q in ranked:
        # Check if all products in quote have good ratings
        all_good = all(is_good_rating(line.product) for line in q.lines)
        if all_good:
            return q
    return None


# ----- Limits -----
def validate_qty(qty: int) -> Tuple[bool, Optional[str]]:
    if qty > MAX_QTY_PER_ITEM:
        return False, f"Maximum {MAX_QTY_PER_ITEM} per item. Use the platform app for larger quantities."
    if qty < 1:
        return False, "Quantity must be at least 1."
    return True, None


def validate_total(total_paise: int) -> Tuple[bool, Optional[str]]:
    if total_paise > MAX_ORDER_VALUE_PAISE:
        return False, f"Order value exceeds Rs {MAX_ORDER_VALUE_PAISE // 100}. Split into multiple orders."
    if total_paise < 0:
        return False, "Total cannot be negative."
    return True, None