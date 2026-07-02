#!/usr/bin/env python3
"""
cli.py

Command-line entry point for the Simplified Trading Bot
(Binance Futures Testnet, USDT-M).

Examples
--------
Market order:
    python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

Limit order:
    python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 65000
"""

import argparse
import sys

from bot.logging_config import setup_logging
from bot.orders import OrderManager
from bot.validators import ValidationError, validate_order_input


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place MARKET or LIMIT orders on Binance Futures Testnet (USDT-M).",
    )
    parser.add_argument(
        "--symbol", required=True, help="Trading pair symbol, e.g. BTCUSDT"
    )
    parser.add_argument(
        "--side", required=True, choices=["BUY", "SELL", "buy", "sell"],
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type", dest="order_type", required=True,
        choices=["MARKET", "LIMIT", "STOP", "market", "limit", "stop"],
        help="Order type: MARKET, LIMIT, or STOP (bonus: stop-limit)",
    )
    parser.add_argument(
        "--quantity", required=True, help="Order quantity, e.g. 0.01"
    )
    parser.add_argument(
        "--price", required=False, default=None,
        help="Limit price (required if --type LIMIT or STOP)",
    )
    parser.add_argument(
        "--stop-price", dest="stop_price", required=False, default=None,
        help="Stop trigger price (required if --type STOP)",
    )
    parser.add_argument(
        "--log-level", default="DEBUG",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="File log verbosity (default: DEBUG)",
    )
    return parser


def print_summary(order: dict) -> None:
    print("\n--- Order Request Summary ---")
    print(f"  Symbol   : {order['symbol']}")
    print(f"  Side     : {order['side']}")
    print(f"  Type     : {order['order_type']}")
    print(f"  Quantity : {order['quantity']}")
    print(f"  Price    : {order['price'] if order['price'] is not None else 'N/A (market order)'}")
    if order.get("stop_price") is not None:
        print(f"  Stop Px  : {order['stop_price']}")
    print("------------------------------\n")


def print_result(result) -> None:
    print("--- Order Response ---")
    if result.success:
        print(f"  Status       : SUCCESS")
        print(f"  Order ID     : {result.order_id}")
        print(f"  Exchange St. : {result.status}")
        print(f"  Executed Qty : {result.executed_qty}")
        print(f"  Avg Price    : {result.avg_price if result.avg_price else 'N/A (not yet filled)'}")
    else:
        print(f"  Status       : FAILED")
        print(f"  Reason       : {result.message}")
    print("-----------------------\n")


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    logger = setup_logging(args.log_level)

    try:
        clean = validate_order_input(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValidationError as exc:
        logger.error("Input validation failed: %s", exc)
        print(f"Invalid input: {exc}")
        return 1

    print_summary(clean)

    try:
        manager = OrderManager()
    except Exception as exc:
        logger.exception("Failed to initialize order manager / client.")
        print(f"Failed to start trading bot: {exc}")
        return 1

    result = manager.place_order(
        symbol=clean["symbol"],
        side=clean["side"],
        order_type=clean["order_type"],
        quantity=clean["quantity"],
        price=clean["price"],
        stop_price=clean["stop_price"],
    )

    print_result(result)

    if result.success:
        print("✅ Order placed successfully.")
        return 0
    else:
        print("❌ Order placement failed. See logs/trading_bot.log for details.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
