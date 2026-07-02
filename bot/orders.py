"""
orders.py

Order placement orchestration: takes already-validated input,
talks to the client layer, and formats the result for the CLI.
"""

from dataclasses import dataclass
from typing import Optional

from bot.client import BinanceClientError, BinanceFuturesTestnetClient
from bot.logging_config import get_logger

logger = get_logger()


@dataclass
class OrderResult:
    success: bool
    message: str
    order_id: Optional[str] = None
    status: Optional[str] = None
    executed_qty: Optional[str] = None
    avg_price: Optional[str] = None
    raw_response: Optional[dict] = None


class OrderManager:
    """
    High-level order placement service used by the CLI layer.
    Wraps the client so callers never see python-binance/network
    exceptions directly -- only OrderResult objects.
    """

    def __init__(self, client: BinanceFuturesTestnetClient = None):
        self.client = client or BinanceFuturesTestnetClient()

    def place_order(self, symbol: str, side: str, order_type: str, quantity, price=None, stop_price=None) -> OrderResult:
        logger.info(
            "Placing %s %s order: symbol=%s qty=%s price=%s stop_price=%s",
            side, order_type, symbol, quantity, price, stop_price,
        )
        try:
            response = self.client.place_order(
                symbol=symbol,
                side=side,
                order_type=order_type,
                quantity=quantity,
                price=price,
                stop_price=stop_price,
            )
            avg_price = response.get("avgPrice")
            # Binance often returns "0.00000" for avgPrice on unfilled/queued
            # limit orders -- surface None instead of a misleading zero.
            if avg_price in (None, "0", "0.00000", "0.0"):
                avg_price = None

            return OrderResult(
                success=True,
                message="Order placed successfully.",
                order_id=str(response.get("orderId")),
                status=response.get("status"),
                executed_qty=response.get("executedQty"),
                avg_price=avg_price,
                raw_response=response,
            )

        except BinanceClientError as exc:
            logger.error("Order placement failed: %s", exc)
            return OrderResult(success=False, message=str(exc))
