"""Comprehensive tests for ranking edge cases and guardrails."""

import pytest
from src.tolmol.core.models import Product, Quote, QuoteLine
from src.tolmol.core.matching import (
    adjusted_rating,
    is_good_rating,
    rank_quotes,
    pick_cheapest,
    pick_best_value,
    PRIOR_WEIGHT,
    CATEGORY_AVG_RATING,
)


class TestAdjustedRatingEdgeCases:
    """Test adjusted_rating with various edge cases."""

    def test_none_rating_returns_zero(self):
        """None rating returns 0.0 (current behavior)."""
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=None, rating_count=10)
        assert adjusted_rating(p) == 0.0

    def test_none_rating_count_returns_raw(self):
        """None rating_count returns raw rating (unadjusted)."""
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=4.5, rating_count=None)
        assert adjusted_rating(p) == 4.5

    def test_zero_rating_count_uses_prior(self):
        """rating_count=0 should use prior (category average)."""
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=1.0, rating_count=0)
        # (0*1.0 + 100*4.0) / 100 = 4.0
        assert adjusted_rating(p) == 4.0

    def test_high_rating_low_count_shrinks_toward_prior(self):
        """High rating with few reviews shrinks toward category average."""
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=5.0, rating_count=1)
        # (1*5.0 + 100*4.0) / 101 = 405/101 = 4.01
        assert adjusted_rating(p) == 4.01

    def test_low_rating_high_count_stays_low(self):
        """Low rating with many reviews stays low."""
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=2.0, rating_count=1000)
        # (1000*2.0 + 100*4.0) / 1100 = 2400/1100 = 2.18
        assert adjusted_rating(p) == 2.18

    def test_rating_out_of_bounds_high(self):
        """Rating > 5 should be rejected at construction."""
        with pytest.raises(ValueError, match="rating must be in"):
            Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=6.0, rating_count=10)

    def test_rating_out_of_bounds_low(self):
        """Rating < 0 should be rejected at construction."""
        with pytest.raises(ValueError, match="rating must be in"):
            Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=-1.0, rating_count=10)

    def test_negative_rating_count(self):
        """Negative rating_count should be rejected at construction."""
        with pytest.raises(ValueError, match="rating_count must be >= 0"):
            Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=4.0, rating_count=-5)

    def test_precision_rounding(self):
        """Check rounding to 2 decimal places."""
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=4.333, rating_count=3)
        # (3*4.333 + 100*4) / 103 = (12.999 + 400) / 103 = 412.999/103 = 4.0097...
        assert adjusted_rating(p) == 4.01

    def test_exact_threshold_boundary(self):
        """Test ratings near 3.7 threshold."""
        # Exactly 3.7 adjusted should be "good"
        # Need: (n*R + 400) / (n+100) = 3.7
        # n*R + 400 = 3.7n + 370
        # n*R = 3.7n - 30
        # R = 3.7 - 30/n
        # For n=100: R = 3.7 - 0.3 = 3.4
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=3.4, rating_count=100)
        assert adjusted_rating(p) == 3.7
        assert is_good_rating(p) is True

    def test_just_below_threshold(self):
        """Just below 3.7 should not be good."""
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=3.39, rating_count=100)
        adj = adjusted_rating(p)
        assert adj < 3.7
        assert is_good_rating(p) is False


class TestIsGoodRatingEdgeCases:
    """Test is_good_rating edge cases."""

    def test_no_rating_not_good(self):
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=None, rating_count=100)
        assert is_good_rating(p) is False

    def test_no_rating_count_uses_raw(self):
        """When no count, uses raw rating directly."""
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=3.7, rating_count=None)
        assert is_good_rating(p) is True

        p2 = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                     pack_size="100g", unit="g", rating=3.6, rating_count=None)
        assert is_good_rating(p2) is False

    def test_unadjusted_raw_rating_comparison(self):
        """Raw rating 3.7 without count is good, but with count might not be."""
        p_raw = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                        pack_size="100g", unit="g", rating=3.7, rating_count=None)
        p_adj = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                        pack_size="100g", unit="g", rating=3.7, rating_count=10)
        # Raw: 3.7 >= 3.7 -> True
        # Adjusted: (10*3.7 + 100*4) / 110 = 3.97 -> True
        assert is_good_rating(p_raw) is True
        assert is_good_rating(p_adj) is True

    def test_rating_37_no_count_good(self):
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=3.7, rating_count=None)
        assert is_good_rating(p) is True


class TestPickBestValueEdgeCases:
    """Test pick_best_value edge cases."""

    def test_empty_quotes_returns_none(self):
        assert pick_best_value([]) is None

    def test_all_quotes_have_errors_returns_none(self):
        q = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=1000,
                  error="API error")
        assert pick_best_value([q]) is None

    def test_quote_with_no_lines(self):
        """Empty quote - all() on empty is True, so it would be picked."""
        q = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=1000)
        result = pick_best_value([q])
        # Current behavior: returns the quote (vacuously true)
        assert result == q

    def test_quote_with_unrated_product_not_good(self):
        """Product with no rating should not count as good."""
        p = Product(platform="zepto", platform_ids={}, name="Test", brand="Test",
                    pack_size="100g", unit="g", rating=None, rating_count=None)
        q = Quote(platform="zepto", lines=[QuoteLine(product=p, quantity=1, line_total_paise=1000)],
                  fees_paise=0, total_paise=1000)
        assert pick_best_value([q]) is None

    def test_mixed_rated_and_unrated(self):
        """Quote with one rated good and one unrated -> not best value."""
        p_good = Product(platform="zepto", platform_ids={}, name="Good", brand="Test",
                         pack_size="100g", unit="g", rating=4.5, rating_count=100)
        p_bad = Product(platform="zepto", platform_ids={}, name="Bad", brand="Test",
                        pack_size="100g", unit="g", rating=None, rating_count=None)
        q = Quote(platform="zepto", lines=[
            QuoteLine(product=p_good, quantity=1, line_total_paise=1000),
            QuoteLine(product=p_bad, quantity=1, line_total_paise=1000),
        ], fees_paise=0, total_paise=2000)
        assert pick_best_value([q]) is None

    def test_picks_cheapest_among_good_rated(self):
        """Should pick cheapest among quotes where ALL products are well-rated."""
        p1 = Product(platform="zepto", platform_ids={}, name="P1", brand="Test",
                     pack_size="100g", unit="g", rating=4.0, rating_count=100)
        p2 = Product(platform="zepto", platform_ids={}, name="P2", brand="Test",
                     pack_size="100g", unit="g", rating=4.5, rating_count=50)

        q1 = Quote(platform="zepto", lines=[QuoteLine(product=p1, quantity=1, line_total_paise=1000)],
                   fees_paise=100, total_paise=1100)
        q2 = Quote(platform="zepto", lines=[QuoteLine(product=p2, quantity=1, line_total_paise=900)],
                   fees_paise=100, total_paise=1000)  # cheaper

        result = pick_best_value([q1, q2])
        assert result == q2  # cheaper and both well-rated

    def test_ignores_cheaper_unrated_quote(self):
        """Should not pick cheaper quote if it has unrated products."""
        p_good = Product(platform="zepto", platform_ids={}, name="Good", brand="Test",
                         pack_size="100g", unit="g", rating=4.0, rating_count=100)
        p_bad = Product(platform="zepto", platform_ids={}, name="Bad", brand="Test",
                        pack_size="100g", unit="g", rating=None, rating_count=None)

        q_good = Quote(platform="zepto", lines=[QuoteLine(product=p_good, quantity=1, line_total_paise=2000)],
                       fees_paise=100, total_paise=2100)
        q_bad = Quote(platform="zepto", lines=[QuoteLine(product=p_bad, quantity=1, line_total_paise=1000)],
                      fees_paise=100, total_paise=1100)  # cheaper but unrated

        result = pick_best_value([q_good, q_bad])
        assert result == q_good  # picks the rated one despite being more expensive


class TestRankQuotesEdgeCases:
    """Test rank_quotes edge cases."""

    def test_empty_list_returns_empty(self):
        assert rank_quotes([]) == []

    def test_all_errors_returns_empty(self):
        q = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=1000, error="err")
        assert rank_quotes([q]) == []

    def test_sorts_by_total_paise(self):
        q1 = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=2000)
        q2 = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=1000)
        q3 = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=1500)
        ranked = rank_quotes([q1, q2, q3])
        assert [q.total_paise for q in ranked] == [1000, 1500, 2000]

    def test_error_quotes_excluded_from_ranking(self):
        q1 = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=1000)
        q2 = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=500, error="error")
        q3 = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=1500)
        ranked = rank_quotes([q1, q2, q3])
        assert len(ranked) == 2
        assert ranked[0].total_paise == 1000


class TestPickCheapestEdgeCases:
    """Test pick_cheapest edge cases."""

    def test_empty_returns_none(self):
        assert pick_cheapest([]) is None

    def test_all_errors_returns_none(self):
        q = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=1000, error="err")
        assert pick_cheapest([q]) is None

    def test_picks_lowest_total(self):
        q1 = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=2000)
        q2 = Quote(platform="zepto", lines=[], fees_paise=0, total_paise=1000)
        assert pick_cheapest([q1, q2]) == q2


# --- Guardrail: Input validation for Product ---
class TestProductValidation:
    """Tests that would require Product validation (not yet implemented)."""

    def test_rating_should_be_0_to_5(self):
        """Rating should be validated to 0-5 range."""
        # This is a design decision: should Product validate?
        # Currently it doesn't - this test documents expected behavior
        pass

    def test_rating_count_should_be_non_negative(self):
        """Rating count should be >= 0."""
        pass