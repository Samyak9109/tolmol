"""Tests for Tolmol Telegram bot."""

import pytest
from datetime import datetime, timedelta
from src.tolmol.bot import TolmolBot, create_bot


class TestAllowlist:
    """Tests for allowlist check (owner-written per ROADMAP)."""

    def test_allowed_user(self):
        """Allowed user ID returns True."""
        bot = TolmolBot(token="test", allowed_user_ids={123, 456})
        assert bot.is_allowed(123) is True
        assert bot.is_allowed(456) is True

    def test_disallowed_user(self):
        """Disallowed user ID returns False."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        assert bot.is_allowed(999) is False

    def test_empty_allowlist(self):
        """Empty allowlist rejects everyone."""
        bot = TolmolBot(token="test", allowed_user_ids=set())
        assert bot.is_allowed(123) is False


class TestDuplicateHandling:
    """Tests for duplicate message handling."""

    def test_first_message_allowed(self):
        """First message with update_id is not duplicate."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        assert bot.is_duplicate(100) is False

    def test_second_message_rejected(self):
        """Same update_id rejected as duplicate."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        bot.is_duplicate(100)  # First call
        assert bot.is_duplicate(100) is True  # Second call

    def test_different_update_ids_allowed(self):
        """Different update_ids are not duplicates."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        bot.is_duplicate(100)
        assert bot.is_duplicate(101) is False


class TestSessionExpiry:
    """Tests for 24-hour session idle expiry."""

    def test_new_user_no_expiry(self):
        """User with no activity has no expiry."""
        bot = TolmolBot(token="test", allowed_user_ids={123}, session_idle_hours=24)
        assert bot.is_session_expired(123) is False

    def test_active_user_no_expiry(self):
        """User with recent activity has no expiry."""
        bot = TolmolBot(token="test", allowed_user_ids={123}, session_idle_hours=24)
        bot.update_activity(123)
        assert bot.is_session_expired(123) is False

    def test_idle_user_expired(self):
        """User idle >24h is expired."""
        bot = TolmolBot(token="test", allowed_user_ids={123}, session_idle_hours=24)
        # Set last activity to 25 hours ago
        bot.last_activity[123] = datetime.now() - timedelta(hours=25)
        assert bot.is_session_expired(123) is True

    def test_exact_24h_expired(self):
        """Exactly 24h idle IS expired (>= 24h)."""
        bot = TolmolBot(token="test", allowed_user_ids={123}, session_idle_hours=24)
        bot.last_activity[123] = datetime.now() - timedelta(hours=24)
        assert bot.is_session_expired(123) is True


class TestMessageParsing:
    """Tests for user message parsing."""

    def test_single_item(self):
        """Single item without qty defaults to 1."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        items = bot._parse_message("milk")
        assert items == [{"query": "milk", "qty": 1}]

    def test_single_item_with_qty(self):
        """Single item with qty."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        items = bot._parse_message("milk 2")
        assert items == [{"query": "milk", "qty": 2}]

    def test_multiple_items_comma(self):
        """Multiple items separated by comma."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        items = bot._parse_message("milk, bread")
        assert items == [{"query": "milk", "qty": 1}, {"query": "bread", "qty": 1}]

    def test_multiple_items_with_qtys(self):
        """Multiple items with quantities."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        items = bot._parse_message("milk 2, bread 1, eggs 6")
        assert items == [
            {"query": "milk", "qty": 2},
            {"query": "bread", "qty": 1},
            {"query": "eggs", "qty": 6}
        ]

    def test_item_name_with_spaces(self):
        """Item name with spaces works."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        items = bot._parse_message("almond milk 2")
        assert items == [{"query": "almond milk", "qty": 2}]

    def test_invalid_qty_fallbacks_to_1(self):
        """Non-numeric qty falls back to 1."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        items = bot._parse_message("milk abc")
        assert items == [{"query": "milk abc", "qty": 1}]


class TestQtyLimits:
    """Tests for quantity limits (5 per item)."""

    def test_qty_5_allowed(self):
        """Qty 5 is allowed."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        items = bot._parse_message("milk 5")
        assert items[0]["qty"] == 5

    def test_qty_6_rejected_at_parse(self):
        """Qty 6 is caught during validation, not parsing."""
        bot = TolmolBot(token="test", allowed_user_ids={123})
        items = bot._parse_message("milk 6")
        # Parsing succeeds, validation happens later
        assert items[0]["qty"] == 6


class TestBotFactory:
    """Tests for bot factory function."""

    def test_create_bot(self):
        """Factory creates bot with correct params."""
        bot = create_bot(
            token="test_token",
            allowed_user_ids={123, 456},
            message_timeout=30,
            approval_timeout=600,
            session_idle_hours=24
        )
        assert isinstance(bot, TolmolBot)
        assert bot.token == "test_token"
        assert bot.allowed_user_ids == {123, 456}
        assert bot.message_timeout == 30
        assert bot.approval_timeout == 600
        assert bot.session_idle == timedelta(hours=24)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])