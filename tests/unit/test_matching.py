"""Tests for matching and ranking logic."""

import pytest
from src.tolmol.core.models import Product
from src.tolmol.core.matching import (
    are_same_item,
    are_similar,
    compare_price_per_unit,
    match_products,
    adjusted_rating,
    is_good_rating,
    rank_quotes,
    pick_cheapest,
    pick_best_value,
    validate_qty,
    validate_total,
    MAX_QTY_PER_ITEM,
    MAX_ORDER_VALUE_PAISE,
    MIN_RATING_GOOD,
)


class TestMatching:
    def test_same_brand_pack_variant(self):
        p1 = Product(
            platform="zepto",
            platform_ids={},
            name="Amul Gold Milk 500ml",
            brand="Amul",
            pack_size="500ml",
            unit="ml",
            variant="full cream",
        )
        p2 = Product(
            platform="swiggy",
            platform_ids={},
            name="Amul Gold Milk 500ml",
            brand="Amul",
            pack_size="500ml",
            unit="ml",
            variant="full cream",
        )
        assert are_same_item(p1, p2) is True

    def test_different_brand_same_size(self):
        p1 = Product(
            platform="zepto",
            platform_ids={},
            name="Amul Gold Milk 500ml",
            brand="Amul",
            pack_size="500ml",
            unit="ml",
        )
        p2 = Product(
            platform="swiggy",
            platform_ids={},
            name="Mother Dairy Milk 500ml",
            brand="Mother Dairy",
            pack_size="500ml",
            unit="ml",
        )
        assert are_same_item(p1, p2) is False
        assert are_similar(p1, p2) is True

    def test_different_size_comparison(self):
        p1 = Product(
            platform="zepto",
            platform_ids={},
            name="Amul Milk 500ml",
            brand="Amul",
            pack_size="500ml",
            unit="ml",
            price_paise=3000,  # Rs 30 for 500ml = Rs 6/100ml
        )
        p2 = Product(
            platform="swiggy",
            platform_ids={},
            name="Amul Milk 1L",
            brand="Amul",
            pack_size="1L",
            unit="ml",
            price_paise=5500,  # Rs 55 for 1L = Rs 5.5/100ml
        )
        # p2 is cheaper per 100ml
        assert compare_price_per_unit(p1, p2) == 1


class TestRanking:
    def test_adjusted_rating_with_count(self):
        p = Product(
            platform="zepto",
            platform_ids={},
            name="Test",
            brand="Test",
            pack_size="100g",
            unit="g",
            rating=4.8,
            rating_count=3,
        )
        # score = (3*4.8 + 100*4.0) / 103 = (14.4 + 400) / 103 = 414.4/103 = 4.02
        assert adjusted_rating(p) == 4.02

    def test_adjusted_rating_no_count(self):
        p = Product(
            platform="zepto",
            platform_ids={},
            name="Test",
            brand="Test",
            pack_size="100g",
            unit="g",
            rating=4.8,
            rating_count=None,
        )
        assert adjusted_rating(p) == 4.8

    def test_good_rating_threshold(self):
        p_good = Product(
            platform="zepto",
            platform_ids={},
            name="Test",
            brand="Test",
            pack_size="100g",
            unit="g",
            rating=4.0,
            rating_count=100,
        )
        # 3.0 with 100 reviews: (100*3.0 + 100*4.0) / 200 = 3.5 < 3.7
        p_bad = Product(
            platform="zepto",
            platform_ids={},
            name="Test",
            brand="Test",
            pack_size="100g",
            unit="g",
            rating=3.0,
            rating_count=100,
        )
        assert is_good_rating(p_good) is True
        assert is_good_rating(p_bad) is False

    def test_qty_limit(self):
        ok, err = validate_qty(MAX_QTY_PER_ITEM)
        assert ok is True
        assert err is None

        ok, err = validate_qty(MAX_QTY_PER_ITEM + 1)
        assert ok is False
        assert "Maximum" in err

    def test_total_limit(self):
        ok, err = validate_total(MAX_ORDER_VALUE_PAISE)
        assert ok is True

        ok, err = validate_total(MAX_ORDER_VALUE_PAISE + 1)
        assert ok is False
        assert "exceeds" in err


class TestQuotes:
    # TODO: Add quote ranking tests when Quote fixtures exist
    pass