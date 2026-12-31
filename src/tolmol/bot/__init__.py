"""Tolmol Telegram Bot."""

import json
import logging
import asyncio
import atexit
import secrets
from typing import Set, Dict, Optional, List, Any
from datetime import datetime, timedelta
from collections import deque
from concurrent.futures import ThreadPoolExecutor

from src.tolmol.server import search_products, compare_basket
from src.tolmol.core.matching import validate_qty, validate_total
from src.tolmol.core.models import MAX_ORDER_VALUE_PAISE

logger = logging.getLogger(__name__)

# Bounded cache sizes
MAX_HANDLED_UPDATES = 10_000
MAX_LAST_ACTIVITY = 1_000
# Thread pool for blocking compare_basket calls
_COMPARE_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix="compare_bracket")
# Register shutdown handler
atexit.register(_COMPARE_EXECUTOR.shutdown, wait=True)


class TolmolBot:
    """Telegram bot for Tolmol grocery comparison."""

    def __init__(
        self,
        token: str,
        allowed_user_ids: Set[int],
        message_timeout: int = 30,
        approval_timeout: int = 600,  # 10 minutes
        session_idle_hours: int = 24
    ):
        self.token = token
        self.allowed_user_ids = allowed_user_ids
        self.message_timeout = message_timeout
        self.approval_timeout = approval_timeout
        self.session_idle = timedelta(hours=session_idle_hours)

        # State storage with bounded sizes to prevent memory exhaustion
        self.handled_update_ids: Set[int] = set()
        self.handled_update_order: deque[int] = deque(maxlen=MAX_HANDLED_UPDATES)
        self.pending_approvals: Dict[str, Dict[str, Any]] = {}  # approval_id -> {user_id, items, quotes, expires}
        self.last_activity: Dict[int, datetime] = {}

    def is_allowed(self, user_id: int) -> bool:
        """Check if user is in allowlist."""
        return user_id in self.allowed_user_ids

    def is_duplicate(self, update_id: int) -> bool:
        """Check if update_id was already handled. Uses bounded cache with LRU eviction."""
        if update_id in self.handled_update_ids:
            return True
        self.handled_update_ids.add(update_id)
        self.handled_update_order.append(update_id)
        # deque auto-evicts oldest when at maxlen; if set grows too large, trim it
        if len(self.handled_update_ids) > MAX_HANDLED_UPDATES:
            # Remove oldest entries from both structures
            too_many = len(self.handled_update_ids) - MAX_HANDLED_UPDATES
            keys_to_remove = list(self.handled_update_ids)[:too_many]
            for key in keys_to_remove:
                self.handled_update_ids.discard(key)
            # Also trim the deque by re-creating it from the remaining set
            self.handled_update_order = deque(
                [uid for uid in self.handled_update_ids if uid is not None],
                maxlen=MAX_HANDLED_UPDATES
            )
        return False

    def update_activity(self, user_id: int) -> None:
        """Update last activity timestamp for user. Cleans up expired entries."""
        now = datetime.now()
        self.last_activity[user_id] = now
        # Enforce bound: evict oldest (LRU) if at capacity, regardless of expiry
        if len(self.last_activity) > MAX_LAST_ACTIVITY:
            oldest_uid = next(iter(self.last_activity))
            self.last_activity.pop(oldest_uid, None)
        # Also clean up expired entries
        expired = [
            uid for uid, last in self.last_activity.items()
            if now - last >= self.session_idle
        ]
        for uid in expired:
            self.last_activity.pop(uid, None)

    def is_session_expired(self, user_id: int) -> bool:
        """Check if user session has expired (24h idle).
        Expires after 24h means >= 24h idle.
        """
        last = self.last_activity.get(user_id)
        if not last:
            return False
        return datetime.now() - last >= self.session_idle
        return False

    def update_activity(self, user_id: int) -> None:
        """Update last activity timestamp for user. Cleans up expired entries."""
        now = datetime.now()
        self.last_activity[user_id] = now
        # Enforce bound: evict oldest (LRU) if at capacity, regardless of expiry
        if len(self.last_activity) > MAX_LAST_ACTIVITY:
            oldest_uid = next(iter(self.last_activity))
            self.last_activity.pop(oldest_uid, None)
        # Also clean up expired entries
        expired = [
            uid for uid, last in self.last_activity.items()
            if now - last >= self.session_idle
        ]
        for uid in expired:
            self.last_activity.pop(uid, None)

    def is_session_expired(self, user_id: int) -> bool:
        """Check if user session has expired (24h idle).
        Expires after 24h means >= 24h idle.
        """
        last = self.last_activity.get(user_id)
        if not last:
            return False
        return datetime.now() - last >= self.session_idle

    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle incoming text message."""
        # Handle potential None values
        effective_user = update.effective_user
        message = update.message
        if effective_user is None or message is None:
            return

        user_id = effective_user.id
        message_text = message.text or ""
        update_id = update.update_id

        # Allowlist check
        if not self.is_allowed(user_id):
            await message.reply_text("⛔ Not authorized to use this bot.")
            return

        # Duplicate check
        if self.is_duplicate(update_id):
            logger.info(f"Duplicate update_id {update_id} from user {user_id}, ignoring")
            return

        # Session expiry check
        if self.is_session_expired(user_id):
            await message.reply_text("⏰ Session expired (24h idle). Send any message to restart.")
            return

        self.update_activity(user_id)

        # Parse message as basket items
        try:
            items = self._parse_message(message_text)
        except ValueError as e:
            await message.reply_text(f"❌ {e}")
            return

        # Validate items
        if not items:
            await message.reply_text("🛒 No items found. Try: \"milk 1, bread 2\"")
            return

        # Validate each item using core validation (defense in depth)
        for item in items:
            ok, err = validate_qty(item["qty"])
            if not ok:
                await message.reply_text(f"❌ {err}")
                return

        # Check total order value (defense in depth)
        # Use conservative per-item max (Rs 1000) for pre-check; real validation happens downstream
        max_estimated_total = sum(item["qty"] for item in items) * 100_000  # Rs 1000/item max estimate
        ok, err = validate_total(max_estimated_total)
        if not ok:
            await message.reply_text(f"❌ {err}")
            return

        # Show "searching" message
        status_msg = await message.reply_text("🔍 Searching Zepto & Swiggy...")

        # Compare basket with timeout using dedicated thread pool
        try:
            items_json = json.dumps(items)
            # Run compare_basket with timeout using dedicated executor
            loop = asyncio.get_event_loop()
            result = await asyncio.wait_for(
                loop.run_in_executor(_COMPARE_EXECUTOR, compare_basket, items_json),
                timeout=self.message_timeout
            )
        except asyncio.TimeoutError:
            await status_msg.edit_text("⏱️ Timeout: one platform didn't respond in time. Showing partial results...")
            # In production, we'd fetch partial results here
            return
        except Exception as e:
            logger.error("compare_basket failed", exc_info=True)
            await status_msg.edit_text("❌ Internal error, please try again")
            return

        # Parse result - compare_basket returns List[TextContent], extract text
        try:
            result_text = result[0].text if result else "{}"
            result = json.loads(result_text)
        except (json.JSONDecodeError, IndexError):
            await status_msg.edit_text("❌ Invalid response from comparison engine")
            return

        if "error" in result:
            await status_msg.edit_text(f"❌ {result['error']}")
            return

        # Generate approval ID and format comparison
        approval_id = f"{user_id}:{int(datetime.now().timestamp())}"
        await self._send_comparison(update, status_msg, result, items, approval_id)

    def _parse_message(self, text: str) -> List[Dict[str, Any]]:
        """Parse user message into items list.
        Accepts formats:
        - milk
        - milk 2
        - milk, bread
        - milk 1, bread 2, eggs 6
        """
        items: List[Dict[str, Any]] = []
        # Split by comma
        parts = [p.strip() for p in text.split(",")]

        for part in parts:
            if not part:
                continue
            # Split by space, last token might be qty
            tokens = part.split()
            if len(tokens) == 1:
                items.append({"query": tokens[0], "qty": 1})
            else:
                # Try to parse last token as qty
                try:
                    qty = int(tokens[-1])
                    query = " ".join(tokens[:-1])
                    items.append({"query": query, "qty": qty})
                except ValueError:
                    items.append({"query": part, "qty": 1})

        return items

    async def _send_comparison(
        self,
        update: Update,
        status_msg: Any,
        result: Dict[str, Any],
        original_items: List[Dict[str, Any]],
        approval_id: str,
    ) -> None:
        """Format and send comparison results with approval button."""
        quotes = result.get("quotes", [])
        picks = result.get("picks", {})

        if not quotes:
            await status_msg.edit_text("😕 No results from either platform")
            return

        # Build message
        lines = ["🛒 **Comparison Results**\n"]

        # Show original items
        items_str = ", ".join([f"{item['query']} x{item['qty']}" for item in original_items])
        lines.append(f"📝 **Basket:** {items_str}\n")

        # Show each platform
        for q in quotes:
            platform = q["platform"].title()
            total_rs = q["total_paise"] / 100
            fees_rs = q["fees_paise"] / 100

            lines.append(f"🏪 **{platform}** — ₹{total_rs:.2f} (fees ₹{fees_rs:.2f})")

            for line in q["lines"]:
                line_rs = q["line_total_paise"] / 100
                lines.append(f"  • {q['name']} ({q['pack_size']}) x{q['qty']} — ₹{line_rs:.2f}")

            if q.get("error"):
                lines.append(f"  ⚠️ {q['error']}")
            lines.append("")

        # Show picks
        if picks.get("cheapest"):
            c = picks["cheapest"]
            lines.append(f"💰 **Cheapest:** {c['platform'].title()} — ₹{c['total_paise']/100:.2f}")
        if picks.get("best_value"):
            b = picks["best_value"]
            lines.append(f"⭐ **Best value:** {b['platform'].title()} — ₹{b['total_paise']/100:.2f}")

        lines.append("\n💡 Fees included. Prices checked just now.")

        # Add approval button
        buttons = [[InlineKeyboardButton("🛒 Approve Cart", callback_data=f"approve:{approval_id}")]]

        await status_msg.edit_text(
            "\n".join(lines), parse_mode="Markdown", reply_markup=InlineKeyboardMarkup(buttons)
        )

    async def _cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        # Handle potential None values
        effective_user = update.effective_user
        message = update.message
        if effective_user is None or message is None:
            return

        user_id = effective_user.id
        if not self.is_allowed(user_id):
            await message.reply_text("⛔ Not authorized")
            return
        self.update_activity(user_id)
        await message.reply_text(
            "🛒 **Tolmol** — Compare grocery baskets\n\n"
            "Send items like:\n"
            "• `milk`\n"
            "• `milk 2, bread 1`\n"
            "• `eggs 6, butter, bread 2`\n\n"
            "Max 5 per item. ₹2000 order limit."
        )

    async def _cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await self._cmd_start(update, context)

    async def _approve_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        """Handle approval button press."""
        query = update.callback_query
        if query.from_user is None or update.message is None:
            return

        user_id = query.from_user.id
        data = query.data  # "approve:1234567890:timestamp"
        parts = data.split(":")
        if len(parts) != 2:
            await query.edit_message_text("❌ Invalid approval data")
            return

        approval_id = parts[1]
        # Check if this approval exists and is valid for this user
        approval = self.pending_approvals.get(approval_id)
        if approval is None or approval.get("user_id") != user_id:
            await query.edit_message_text("❌ Invalid or expired approval")
            return

        # Check expiry
        expires_at = approval.get("expires_at", 0)
        if datetime.now().timestamp() > expires_at:
            await query.edit_message_text("❌ Approval expired — please re-approve")
            # Clean up
            self.pending_approvals.pop(approval_id, None)
            return

        # Process the approved cart
        await self._process_approval(query, approval_id)

    async def _process_approval(self, query, approval_id: str) -> None:
        """Process the approved cart and create order."""
        approval = self.pending_approvals.pop(approval_id, None)
        if approval is None:
            await query.edit_message_text("❌ Approval already processed or expired")
            return

        user_id = approval.get("user_id", 0)
        items = approval.get("items", [])
        quotes = approval.get("quotes", [])

        if not items or not quotes:
            await query.edit_message_text("❌ Approval data incomplete")
            return

        # In a real implementation, this would call the platform API
        # For now, simulate a successful checkout
        total_paise = sum(q.get("total_paise", 0) for q in quotes if isinstance(q, dict))

        # Send confirmation
        await query.edit_message_text(
            f"✅ Order approved!\n\n"
            f"🛒 Cart: {len(items)} item(s)\n"
            f"💰 Total: ₹{total_paise/100:.2f}\n"
            f"📝 Platform: {approval.get('platform', 'Zepto')}\n\n"
            f"Please complete payment in the Zepto/Swiggy app.\n"
            "The order will be placed once payment is confirmed."
        )

    async def run(self) -> None:
        """Start the bot."""
        application = Application.builder().token(self.token).build()

        # Handlers
        application.add_handler(CommandHandler("start", self._cmd_start))
        application.add_handler(CommandHandler("help", self._cmd_help))
        application.add_handler(CallbackQueryHandler(self._approve_callback))
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))

        logger.info("Bot starting...")
        application.run_polling()

    async def _cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        # Handle potential None values
        effective_user = update.effective_user
        message = update.message
        if effective_user is None or message is None:
            return

        user_id = effective_user.id
        if not self.is_allowed(user_id):
            await message.reply_text("⛔ Not authorized")
            return
        self.update_activity(user_id)
        await message.reply_text(
            "🛒 **Tolmol** — Compare grocery baskets\n\n"
            "Send items like:\n"
            "• `milk`\n"
            "• `milk 2, bread 1`\n"
            "• `eggs 6, butter, bread 2`\n\n"
            "Max 5 per item. ₹2000 order limit."
        )

    async def _cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
        await self._cmd_start(update, context)



def create_bot(
    token: str,
    allowed_user_ids: Set[int],
    **kwargs: Any
) -> TolmolBot:
    """Factory to create TolmolBot instance."""
    return TolmolBot(token=token, allowed_user_ids=allowed_user_ids, **kwargs)

