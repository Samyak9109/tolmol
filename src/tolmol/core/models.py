"""Core data models for Tolmol."""

from dataclasses import dataclass
from typing import Optional, List, Dict
import re


# ---- Validation constants ----
MAX_PRICE_PAISE = 10_000_000  # Rs 100,000
MIN_BASE_QTY = 0.1  # minimum 0.1g or 0.1ml
PACK_SIZE_PATTERN = re.compile(r"^(\d+(?:\.\d+)?)\s*(g|kg|ml|l|pcs?)$", re.IGNORECASE)


def _validate_price_paise(value: int) -> int:
    if value < 0:
        raise ValueError(f"price_paise must be >= 0, got {value}")
    if value > MAX_PRICE_PAISE:
        raise ValueError(f"price_paise exceeds maximum {MAX_PRICE_PAISE}")
    return value


def _validate_rating(value: Optional[float]) -> Optional[float]:
    if value is not None and (value < 0 or value > 5):
        raise ValueError(f"rating must be in [0, 5], got {value}")
    return value


def _validate_rating_count(value: Optional[int]) -> Optional[int]:
    if value is not None and value < 0:
        raise ValueError(f"rating_count must be >= 0, got {value}")
    return value


@dataclass(frozen=True)
class Product:
    """Unified product representation across platforms."""
    platform: str  # "zepto" | "swiggy"
    platform_ids: Dict[str, Optional[str]]  # e.g., {"product_variant_id": "...", "store_product_id": "..."}
    name: str
    brand: str
    pack_size: str  # e.g., "500ml", "1kg"
    unit: str  # "g", "ml", "pcs", "kg", "l"
    variant: Optional[str] = None  # e.g., "full cream", "skim"
    price_paise: int = 0
    rating: Optional[float] = None
    rating_count: Optional[int] = None
    in_stock: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, 'price_paise', _validate_price_paise(self.price_paise))
        object.__setattr__(self, 'rating', _validate_rating(self.rating))
        object.__setattr__(self, 'rating_count', _validate_rating_count(self.rating_count))
        # Validate pack_size format
        if not PACK_SIZE_PATTERN.match(self.pack_size.strip()):
            raise ValueError(f"pack_size must match pattern <number><unit>, got '{self.pack_size}'")

    @property
    def price_per_unit_paise(self) -> Optional[float]:
        """Price per 100g or 100ml for comparison. None if unit not convertible."""
        if self.price_paise <= 0:
            return None
        match = PACK_SIZE_PATTERN.match(self.pack_size.strip())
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
        if base_qty < MIN_BASE_QTY:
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
    missing: Optional[List[str]] = None
    error: Optional[str] = None
    approval_request_id: Optional[str] = None  # generated when user approves via Telegram button

    def __post_init__(self) -> None:
        if self.missing is None:
            object.__setattr__(self, 'missing', [])


# ----- Limits -----
MAX_QTY_PER_ITEM = 5
MAX_ORDER_VALUE_PAISE = 200_000  # Rs 2,000
MIN_RATING_GOOD = 3.7