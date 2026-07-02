"""
client.py

Thin wrapper around python-binance's Client, pinned to the
Binance Futures (USDT-M) Testnet endpoint.

Keeping this as its own layer means:
- credentials/URL config live in exactly one place
- orders.py never talks to python-binance directly
- it's easy to swap in a raw `requests`-based implementation later
  without touching any CLI / business logic code
"""

import os

from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from dotenv import load_dotenv
from requests.exceptions import RequestException

from bot.logging_config import get_logger

logger = get_logger()

FUTURES_TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(Exception):
    """Raised for any client-layer failure (auth, network, or API error)."""


class BinanceFuturesTestnetClient:
    """
    Wraps python-binance's Client object, hard-pinned to the
    USDT-M Futures Testnet base URL.
    """

    def __init__(self, api_key: str = None, api_secret: str = None):
        load_dotenv()  # pulls BINANCE_API_KEY / BINANCE_API_SECRET from .env if present

        self.api_key = api_key or os.getenv("BINANCE_API_KEY")
        self.api_secret = api_secret or os.getenv("BINANCE_API_SECRET")

        if not self.api_key or not self.api_secret:
            raise BinanceClientError(
                "Missing API credentials. Set BINANCE_API_KEY and "
                "BINANCE_API_SECRET as environment variables or in a .env file."
            )

        try:
            self.client = Client(self.api_key, self.api_secret, testnet=True)
            # Explicitly pin the Futures REST base URL to the testnet host,
            # since python-binance's `testnet` flag primarily affects the
            # spot endpoint depending on library version.
            self.client.FUTURES_URL = FUTURES_TESTNET_BASE_URL + "/fapi"
            logger.debug(
                "Initialized Binance client. FUTURES_URL=%s", self.client.FUTURES_URL
            )
        except Exception as exc:
            logger.exception("Failed to initialize Binance client.")
            raise BinanceClientError(f"Client initialization failed: {exc}") from exc

    def place_order(self, symbol: str, side: str, order_type: str, quantity, price=None, stop_price=None):
        """
        Place a MARKET, LIMIT, or STOP (stop-limit) order on Futures Testnet.
        Returns the raw JSON response dict from Binance on success.
        Raises BinanceClientError on any failure (API, order, or network).
        """
        params = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }
        if order_type == "LIMIT":
            params["price"] = str(price)
            params["timeInForce"] = "GTC"  # Good-Til-Canceled, required for LIMIT
        elif order_type == "STOP":
            # Binance Futures STOP = stop-limit: triggers a LIMIT order once
            # stopPrice is touched.
            params["price"] = str(price)
            params["stopPrice"] = str(stop_price)
            params["timeInForce"] = "GTC"

        logger.info("Submitting order request: %s", params)
        logger.debug("Full outbound request payload: %s", params)

        try:
            response = self.client.futures_create_order(**params)
            logger.info(
                "Order accepted: orderId=%s status=%s",
                response.get("orderId"),
                response.get("status"),
            )
            logger.debug("Full inbound response payload: %s", response)
            return response

        except BinanceOrderException as exc:
            logger.error("Order rejected by exchange: %s", exc)
            raise BinanceClientError(f"Order rejected: {exc}") from exc

        except BinanceAPIException as exc:
            logger.error("Binance API error: code=%s message=%s", exc.code, exc.message)
            raise BinanceClientError(
                f"Binance API error ({exc.code}): {exc.message}"
            ) from exc

        except RequestException as exc:
            logger.error("Network error while contacting Binance: %s", exc)
            raise BinanceClientError(f"Network error: {exc}") from exc

        except Exception as exc:
            logger.exception("Unexpected error while placing order.")
            raise BinanceClientError(f"Unexpected error: {exc}") from exc

    def get_account_balance(self):
        """Convenience helper: fetch USDT-M futures account balance (optional use)."""
        try:
            logger.info("Requesting futures account balance.")
            balances = self.client.futures_account_balance()
            logger.debug("Balance response: %s", balances)
            return balances
        except Exception as exc:
            logger.exception("Failed to fetch account balance.")
            raise BinanceClientError(f"Failed to fetch balance: {exc}") from exc
