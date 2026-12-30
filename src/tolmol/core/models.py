"""Core data models for Tolmol."""

from dataclasses import dataclass
from typing import Optional, List


@dataclass(frozen=True)
class Product:
    """Unified product representation across platforms."""
    platform: str  # "zepto" | "swiggy"
    platform_ids: dict  # e.g., {"product_variant_id": "...", "store_product_id": "..."}
    name: str
    brand: str
    pack_size: str  # e.g., "500ml", "1kg"
    unit: str  # "g", "ml", "pcs", "kg", "l"
    variant: Optional[str] = None  # e.g., "full cream", "skim"
    price_paise: int = 0
    rating: Optional[float] = None
    rating_count: Optional[int] = None
    in_stock: bool = True

    @property
    def price_per_unit_paise(self) -> Optional[float]:
        """Price per 100g or 100ml for comparison. None if unit not convertible."""
        if self.price_paise <= 0:
            return None
        # Parse pack_size like "500ml", "1kg", "200g"
        import re
        match = re.match(r"([\d.]+)\s*([a-zA-Z]+)", self.pack_size)
        if not match:
            return None
        qty = float(match.group(1))
        unit = match.group(2).lower()
        # Convert to base unit
        if unit in ("g", "gram", "grams"):
            base_qty = qty
        elif unit in ("kg", "kgs"):
            base_qty = qty * 1000
        elif unit in ("ml", "milliliter", "milliliters"):
            base_qty = qty
        elif unit in ("l", "liter", "liters"):
            base_qty = qty * 1000
        elif unit in ("pcs", "pc", "piece", "pieces"):
            base_qty = qty
        else:
            return None
        if base_qty <= 0:
            return None
        return round(self.price_paise * 100 / base_qty, 2)


@dataclass(frozen=True)
class QuoteLine:
    product: Product
    quantity: int
    line_total_paise: int


@dataclass(frozen=True)
class Quote:
    """A platform's quote for a basket."""
    platform: str
    lines: List[QuoteLine]
    fees_paise: int
    total_paise: int
    eta_minutes: Optional[int] = None
    missing: List[str] = None
    error: Optional[str] = None

    def __post_init__(self):
        if self.missing is None:
            object.__setattr__(self, 'missing', [])


# ----- Limits -----
MAX_QTY_PER_ITEM = 5
MAX_ORDER_VALUE_PAISE = 200_000  # Rs 2,000
MIN_RATING_GOOD = 3.7