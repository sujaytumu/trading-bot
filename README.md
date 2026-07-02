# Simplified Trading Bot — Binance Futures Testnet (USDT-M)

A small, structured Python CLI application for placing MARKET, LIMIT, and
(bonus) STOP (stop-limit) orders on the Binance USDT-M Futures Testnet.

## Project Structure

```
trading_bot/
  bot/
    __init__.py
    client.py         # Binance client wrapper (pinned to Futures Testnet)
    orders.py         # Order placement orchestration
    validators.py      # Input validation (no network dependency)
    logging_config.py  # Rotating file + console logging setup
  cli.py                # CLI entry point (argparse)
  logs/
    trading_bot.log     # Generated at runtime
  requirements.txt
  .env.example
  README.md
```

**Design notes**
- `validators.py` has zero dependency on the network or the Binance SDK, so
  input rules can be tested in isolation.
- `client.py` is the only file that talks to `python-binance` / the network.
  Swapping it for a raw `requests`-based implementation later would not
  require touching `orders.py` or `cli.py`.
- `orders.py` sits between the CLI and the client, translating client-layer
  exceptions into a simple `OrderResult` object so the CLI never has to
  catch Binance-specific exception types.

## Setup

### 1. Create a Binance Futures Testnet account
- Go to https://testnet.binancefuture.com
- Log in with a GitHub account (Testnet uses GitHub OAuth)
- Generate an API Key + Secret from the API Key panel

### 2. Clone and install

```bash
git clone <this-repo-url>
cd trading_bot
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure credentials

```bash
cp .env.example .env
```

Edit `.env`:

```
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

The bot reads these via `python-dotenv` at startup. Alternatively, export
them directly as environment variables — either approach works.

## Usage

### Market order

```bash
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

### Limit order

```bash
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 70000
```

### Stop-Limit order (bonus)

```bash
python cli.py --symbol BTCUSDT --side BUY --type STOP --quantity 0.01 --price 65500 --stop-price 65000
```

### All CLI flags

| Flag           | Required          | Description                                  |
|----------------|--------------------|-----------------------------------------------|
| `--symbol`     | Yes                | Trading pair, e.g. `BTCUSDT`                   |
| `--side`       | Yes                | `BUY` or `SELL`                                |
| `--type`       | Yes                | `MARKET`, `LIMIT`, or `STOP`                   |
| `--quantity`   | Yes                | Order quantity, e.g. `0.01`                    |
| `--price`      | For LIMIT / STOP   | Limit price                                    |
| `--stop-price` | For STOP           | Trigger price for the stop-limit order          |
| `--log-level`  | No (default DEBUG) | File log verbosity: DEBUG/INFO/WARNING/ERROR   |

### Sample output

```
--- Order Request Summary ---
  Symbol   : BTCUSDT
  Side     : BUY
  Type     : MARKET
  Quantity : 0.01
  Price    : N/A (market order)
------------------------------

--- Order Response ---
  Status       : SUCCESS
  Order ID     : 123456789
  Exchange St. : FILLED
  Executed Qty : 0.010
  Avg Price    : 64832.10
-----------------------

✅ Order placed successfully.
```

## Logging

Every request is logged twice:
- **Console** (INFO+): concise, human-readable progress lines.
- **File** (`logs/trading_bot.log`, DEBUG+): full request payloads, full
  response payloads, and full exception tracebacks on failure. The file
  handler rotates at 2MB with 5 backups so it never grows unbounded.

## Error Handling

The app distinguishes and logs three failure classes distinctly:
- **Input validation errors** (bad symbol, bad side, missing price for
  LIMIT/STOP, non-positive quantity, etc.) — caught before any network call
  is made, with a clear CLI message.
- **Exchange/API errors** (`BinanceAPIException`, `BinanceOrderException`) —
  e.g. insufficient testnet balance, invalid symbol on the exchange, order
  rejected by risk checks. The exchange's error code and message are
  surfaced to the user and logged.
- **Network errors** (`requests.exceptions.RequestException`) — timeouts,
  DNS failures, connection resets.

In every case, `cli.py` exits with code `0` on success and `1` on failure,
so the tool is safe to use in scripts/CI.

## Assumptions

- Only USDT-M Futures Testnet is targeted (per the task spec); Coin-M and
  Spot are out of scope.
- `LIMIT` orders are always placed with `timeInForce=GTC` (Good-Til-Canceled)
  since the task did not specify IOC/FOK behavior.
- Quantity/price precision (tick size, lot size) is **not** auto-rounded to
  each symbol's exchange filters — the user is expected to pass values that
  respect `BTCUSDT`'s (or the chosen symbol's) filters. Binance will reject
  the order with a clear API error if not, which the bot surfaces via
  logging and CLI output.
- The bonus feature implemented is a third order type: **STOP** (stop-limit),
  since it reuses the existing LIMIT plumbing with minimal additional
  surface area while still exercising `stopPrice` handling end-to-end.
- Credentials are read from a `.env` file (via `python-dotenv`) or from the
  shell environment; they are never hard-coded or logged.

## Testing without live credentials

The validation layer (`bot/validators.py`) has no network dependency and
can be exercised directly:

```bash
python3 -c "
from bot.validators import validate_order_input
print(validate_order_input('BTCUSDT', 'BUY', 'MARKET', '0.01'))
"
```

To test the full CLI → client pipeline without live Testnet credentials,
the underlying `binance.client.Client` can be mocked (see the pattern used
during development in this repo's history) — this is how the sample log
lines in `logs/trading_bot.log` for this submission were produced for a
MARKET and a LIMIT order, using mocked exchange responses. Once real
Testnet API keys are added to `.env`, the exact same CLI commands will
place live testnet orders and produce real exchange responses in the same
log file.
