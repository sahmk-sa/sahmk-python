# SAHMK Python SDK

[![Official Source](https://img.shields.io/badge/Source-Official%20Only-0A66C2?style=for-the-badge)](https://github.com/sahmk-sa/sahmk-python)

> **Official distribution:** GitHub (`sahmk-sa/sahmk-python`) and PyPI (`sahmk`) only. Do not install from third-party forks.

Official Python SDK for [Sahmk](https://sahmk.sa/developers) — Saudi market data and richer market workflows for developers.

Use one client for live Tadawul quotes, market-level insights, company/fundamental data, financials, events, and historical series.

## Features

- **Real-time quotes** for every company listed on TASI and Nomu
- **Batch quotes** for up to 50 symbols per request
- **Historical and intraday OHLCV** (`1min`, `5min`, `15min`, `30min`, `60min`, `1d`, `1w`, `1mo`; plan-limited)
- **Market overview** with index scoping (`TASI`/`NOMU`)
- **Market depth** order book snapshots (entitlement-gated)
- **Live trades** recent prints, per-session recovery with cursor paging, and real-time tape (Pro+)
- **Company directory** endpoint for symbol discovery
- **Company/fundamental** data (plan-dependent fields)
- **Financials, dividends, and events** endpoints (by plan)
- **WebSocket streaming** for quotes, depth, and trades (Pro+/entitled)
- **Portfolios**: create, record transactions, reconcile holdings, and read P&L and performance
- **Webhooks and alerts**: register a webhook and get price alerts by webhook, email, or WhatsApp (Pro+)
- **Typed** responses and method signatures, with a `py.typed` marker for type checkers

## Installation

```bash
pip install sahmk
```

Python 3.9 or newer. For local development:

```bash
git clone https://github.com/sahmk-sa/sahmk-python.git
cd sahmk-python
pip install -e ".[dev]"
pytest
```

Using an AI agent instead of code? See the [SAHMK MCP server](https://github.com/sahmk-sa/sahmk-mcp),
or connect to the hosted one at `https://mcp.sahmk.sa/mcp` with nothing to install.

## Security

- Use environment variables for API keys (recommended: `SAHMK_API_KEY`).
- Never commit API keys to source control, notebooks, or logs.
- If a key is exposed, rotate it immediately from your Sahmk dashboard.

## Quick Start

```python
import os
from sahmk import SahmkClient

client = SahmkClient(os.environ["SAHMK_API_KEY"])  # also works as: with SahmkClient(...) as client:

quote = client.quote("2222")
print(f"{quote['name_en']}: {quote['price']} SAR ({quote['change_percent']}%)")

market = client.market_summary(index="TASI")
print(f"TASI: {market['index_value']} ({market['index_change_percent']}%)")

# Batch quotes are Starter+ plan.
for q in client.quotes(["2222", "1120", "7010"])["quotes"]:
    print(f"{q['symbol']}: {q['price']}")
```

## Identifier Resolution (Quotes)

`quote()` and `quotes()` accept either traditional symbols or resolvable identifiers:

- Symbol: `"2222"`
- Arabic company name: `"أرامكو السعودية"`
- English company name/alias: `"Aramco"`

An ambiguous name raises `SahmkAmbiguousIdentifierError` with the candidates, and an
unknown one raises `SahmkUnknownIdentifierError`.

```python
q1 = client.quote("2222")              # classic symbol usage
q2 = client.quote("أرامكو السعودية")   # Arabic identifier
q3 = client.quote("Aramco")            # English alias

batch = client.quotes(["2222", "الراجحي", "SABIC"])
for q in batch.quotes:
    print(q.requested_identifier, "=>", q.symbol)

if batch.ambiguous:
    print("Ambiguous:", batch.ambiguous)
if batch.unknown:
    print("Unknown:", batch.unknown)
```

Resolution details are on the typed objects:

```python
quote = client.quote("Aramco")
print(quote.requested_identifier)      # Aramco
print(quote.resolved_symbol)           # 2222
print(quote.resolution.matched_by)     # alias
```

## Company Directory / Symbol Discovery

Use `companies()` as the canonical symbol-discovery path before calling
`quote()` or `company()`.

```python
# Search by symbol or name
directory = client.companies(search="aram")
for row in directory["results"]:
    print(row["symbol"], row.get("name_en") or row.get("name"))
```

```python
# Filter by market (TASI / NOMU, NOMUC alias is accepted)
nomu_companies = client.companies(market="NOMUC", limit=20)
print(nomu_companies["count"])
```

```python
# Companies with accumulated losses at 50% of capital or more.
# Also: "flagged", "not_flagged", "unknown", "not_applicable", "20_35", "35_50".
# Status comes from the Saudi Exchange list of companies with accumulated losses
# and company disclosures; "unknown" only when neither covers the company.
# ETFs, closed-end funds and Sukuk are "not_applicable".
flagged = client.companies(accumulated_losses="50_plus")
for row in flagged["results"]:
    print(row["symbol"], row["screening"]["accumulated_losses"])
```

```python
# Pagination loop with offset
offset = 0
page_size = 100

while True:
    page = client.companies(limit=page_size, offset=offset)
    for company in page["results"]:
        print(company["symbol"])

    offset += page_size
    if offset >= page["total"]:
        break
```

Recommended flow:

1. Discover valid symbols with `companies()`.
2. Call `quote(symbol)` / `company(symbol)` with a validated symbol.

## Production Reliability

- The client retries transient failures: **HTTP 429** and **5xx** errors, and timeouts.
- Writes (POST, PATCH, DELETE) are retried only on **429**. A write that timed out or got a 5xx may already have been applied, so it is raised instead of being sent again. Use `idempotency_key` on portfolio transactions to resend one safely.
- Defaults: `retries=3`, `backoff_factor=0.5` (0.5s, 1s, 2s).
- Invalid symbols, authentication failures, and plan-access errors are **not retryable**.

```python
from sahmk import SahmkClient

client = SahmkClient("your_api_key", retries=3, backoff_factor=0.5)
```

## Plan Behavior

Some methods are plan-gated (for example `quotes`, `historical`, `financials`, `dividends`, `events`).
When your plan does not include an endpoint, the API returns an error response (not retried automatically).

Historical data availability is plan-based:

- Free: no historical access
- Starter: `1d`, `1w`, `1mo`
- Pro: Starter intervals + `15min`, `30min`, `60min`, each up to 90 days
- Business: Pro intervals + `5min` (up to 90 days); `15min` and `30min` up to 6 months; `60min` up to 1 year
- Enterprise: custom interval access, including `1min` where enabled, by agreement

Legacy aliases `30m`, `60m`, and `1m` are still accepted. `1m` means one **month**
(`1mo`), not one minute; use `1min` for one-minute bars. Use `limit` (default 500,
max 2000) and `offset` to page through long ranges.

Bars come oldest first, so a range longer than `limit` is missing its **latest** bars.
Check `has_more` before using the result:

```python
page = client.historical("2222", from_date="2020-01-01", limit=2000)
bars = list(page.data)
while page.has_more:
    page = client.historical("2222", from_date="2020-01-01", limit=2000, offset=len(bars))
    bars.extend(page.data)
```

Out-of-plan interval/range requests are returned by the API as `403 PLAN_LIMIT`.
The SDK does not hard-block these requests client-side; it passes the API response through.

## CLI Quick Start

```bash
export SAHMK_API_KEY="your_api_key"
sahmk quote 2222
sahmk market status
sahmk market summary --index NOMU
sahmk market gainers --limit 5 --index NOMUC
sahmk historical 2222 --from 2026-01-01 --to 2026-01-28
sahmk historical 2222 --from 2026-01-01 --to 2026-01-03 --interval 60min
sahmk historical 2222 --from 2026-11-20 --to 2026-11-24 --interval 5min --limit 2000
sahmk historical 9607 --from 2026-08-01 --to 2026-08-31 --adjustment none
sahmk companies --search aram
sahmk companies --accumulated-losses 50_plus --limit 20
sahmk company 2222
sahmk financials 2222
sahmk ratios 2222 --history latest --period annual --metrics core
sahmk compare 2222,1120 --metrics extended
sahmk dividends 2222 --limit 25
sahmk corporate-actions 1010
sahmk events --symbol 2222 --limit 5
sahmk events --type dividend --limit 20 --offset 20
sahmk depth 2222 --levels 5
sahmk trades 2222 --limit 20
sahmk trades 2222 --date 2026-11-22 --limit 200
sahmk stream 2222,1120
sahmk stream-depth 2222,1120 --levels 5
sahmk stream-trades 2222,1120
```

You can also pass the key directly:

```bash
sahmk quote 2222 --api-key your_api_key
```

## Typed Responses

Most methods return typed objects with IDE autocomplete while preserving dict-style access.
Analytics methods (`ratios`, `compare`) and portfolio methods return the API's JSON as plain dicts.

```python
quote = client.quote("2222")
print(quote.price)
print(quote.liquidity.net_value)

# Backwards-compatible dict access
print(quote["price"])
print(quote.get("volume"))
print(quote.raw)
```

## Financials & Analytics

```python
client.financials("1120", history="3y", result="latest")
client.financials("1120", period="quarterly", limit=8)
client.ratios("1120")
client.ratios("1120", include_partial=True)        # include the current partial year
client.ratios("1120", history="5y", period="quarterly", metrics="extended")
client.compare(["1120", "1180", "1010"])
client.compare(["1120", "1180", "1010", "2222"], metrics="extended")
client.compare(["1120", "1180"], strict=True)       # drop symbols with missing ratios

client.dividends("2222", limit=25)
client.corporate_actions("1010", type="BONUS_ISSUE")   # completed bonus issues and splits
client.events(symbol="2222", type="DIVIDEND_ANNOUNCEMENT", importance="important", limit=20)
```

Statement rows carry the full lines for the company's statement template:

```python
f = client.financials("2222", period="quarterly", history="3y")
f.statement_template            # "general", "bank" or "insurance"
f.currency, f.reporting_currency  # ("SAR", "SAR"); amounts are always SAR

row = f.income_statements[0]
row.total_revenue, row.cost_of_revenue, row.ebitda, row.zakat_and_income_tax, row.basic_eps

bs = f.balance_sheets[0]
bs.cash_and_cash_equivalents, bs.inventories, bs.total_current_assets, bs.long_term_debt

cf = f.cash_flows[0]
cf.capital_expenditures, cf.dividends_paid   # outflows are negative

bank = client.financials("1120").income_statements[0]
bank.net_interest_income, bank.operating_expenses, bank.credit_loss_provisions
```

A line is `None` when the company does not report it or it does not apply to the
template. Costs and expenses are positive amounts. `metrics="core"` returns short rows.

Analytics responses carry a short `meta` with `period`, `metrics`, and `warnings`.

## Market Status

```python
status = client.market_status()
print(status.is_open)      # True, False, or None when unknown
print(status.session)      # e.g. REGULAR, CLOSING_AUCTION, CLOSED
print(status.next_close)   # scheduled end of trading
```

Available on every plan. It covers shares, REITs and closed-end funds; ETFs, Sukuk and
bonds stop at 15:00. On delayed plans it follows the published schedule.

## Market Index Scoping

Supported values:

- `TASI`
- `NOMU`
- `NOMUC` alias (normalized to `NOMU`)

```python
summary = client.market_summary(index="NOMUC")
print(summary.index)       # NOMU
print(summary.is_delayed)  # True/False by entitlement
```

Quote and market methods take an optional `data_mode` of `"realtime"` or `"delayed"`.
Leave it out to get the best your plan includes; `"realtime"` needs a plan with real-time access.

```python
client.quote("2222", data_mode="delayed")
client.gainers(limit=5, data_mode="delayed")
```

## API Reference

Base URL: `https://api.sahmk.sa/api/v1`

| Endpoint | Plan | Description |
|----------|------|-------------|
| `GET /quote/{symbol}/` | Free | Stock quote |
| `GET /quotes/?symbols=...` | Starter+ | Batch quotes (up to 50) |
| `GET /historical/{symbol}/` | Starter+ | Historical and intraday OHLCV (`1min` … `1mo`, `limit`/`offset`, plan-limited) |
| `GET /market/summary/` | Free | Market overview |
| `GET /market/gainers/` | Free | Top gainers |
| `GET /market/losers/` | Free | Top losers |
| `GET /market/volume/` | Free | Volume leaders |
| `GET /market/value/` | Free | Value leaders |
| `GET /market/sectors/` | Free | Sector performance |
| `GET /market/depth/{symbol}/` | Entitled | Market depth / order book (`levels` 1-20). [Request access](https://www.sahmk.sa/developers/dashboard/realtime-access) |
| `GET /market/trades/{symbol}/` | Pro+ | Live trade prints (`limit` 1-200; `date`/`after_seq`/`cursor` session recovery) |
| `GET /companies/` | Free | Company directory and symbol discovery |
| `GET /company/{symbol}/` | Free+ | Company info (tiered by plan) |
| `GET /financials/{symbol}/` | Starter+ | Financial statements |
| `GET /analytics/ratios/{symbol}/` | Starter+ | Analytics ratios for one company |
| `GET /analytics/compare/` | Starter+ | Analytics comparison across companies |
| `GET /dividends/{symbol}/` | Starter+ | Dividend history and yield |
| `GET /corporate-actions/` | Starter+ | Completed bonus issues and share splits |
| `GET /events/` | Pro+ | AI-generated stock events; `Event.source` names the official announcement (Saudi Exchange or CMA) when there is one |
| `GET, POST /portfolios/` | Free+ | List or create portfolios |
| `GET, PATCH, DELETE /portfolios/{id}/` | Free+ | Read, edit, or delete one portfolio |
| `GET, POST /portfolios/{id}/transactions/` | Free+ | Ledger, or append one transaction or a batch |
| `POST /portfolios/{id}/transactions/{tx}/reverse/` | Free+ | Reverse the latest transaction |
| `POST /portfolios/{id}/holdings/set/` | Free+ | Reconcile holdings (dry run, then apply) |
| `GET /portfolios/{id}/holdings/summary/` | Free+ | Cash, holdings, and P&L |
| `GET /portfolios/{id}/performance/` | Free+ | Daily equity series |
| `GET, POST /webhooks/` | Pro+ | List or register webhooks |
| `DELETE /webhooks/{id}/`, `POST /webhooks/{id}/verify/` | Pro+ | Delete a webhook, or retry its verification |
| `POST /webhooks/{id}/test-delivery/` | Pro+ | Send a signed test event |
| `GET, POST /alerts/` | Pro+ | List or create alerts |
| `GET, PATCH, DELETE /alerts/{id}/` | Pro+ | Read, move, or delete one alert |
| `GET /alerts/symbol-context/` | Pro+ | Price, limit and average volume figures for choosing a threshold |

All endpoints require `X-API-Key`.

Full docs: [sahmk.sa/developers/docs](https://sahmk.sa/developers/docs)

## Examples

Example scripts:

- [quote.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/quote.py)
- [batch_quotes.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/batch_quotes.py)
- [historical.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/historical.py)
- [market_summary.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/market_summary.py)
- [depth.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/depth.py)
- [trades.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/trades.py)
- [analytics.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/analytics.py)
- [websocket_stream.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/websocket_stream.py)
- [websocket_depth.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/websocket_depth.py)
- [websocket_trades.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/websocket_trades.py)

## Market Depth

Market depth REST and WebSocket access are entitlement-gated. Request access from the
[developer realtime-access dashboard](https://www.sahmk.sa/developers/dashboard/realtime-access).

```python
depth = client.depth("2222", levels=5)
print(depth.best_bid, depth.best_ask, depth.spread)
for level in depth.bids:
    print(level.level, level.price, level.quantity)
```

CLI:

```bash
sahmk depth 2222 --levels 5
sahmk stream-depth 2222,1120 --levels 5
```

## Live Trades (Pro+)

Recent trade prints (REST) and a real-time tape (WebSocket). Included in Pro and above;
there is nothing extra to request.

```python
trades = client.trades("2222", limit=20)
print(trades.count, trades.summary.trade_value)
for event in trades.events:
    print(event.event_time, event.price, event.quantity, event.side or "-")
```

`event.side` is `"buy"`, `"sell"`, or `None` when the side is not available.
Each print also carries `event.trade_seq`. The symbol, the Asia/Riyadh day of
`event_time`, and `trade_seq` together identify a print.

### Recovering a session

Pass `date` to read one Asia/Riyadh session from the recent tape (about three days)
in receive order. Dated calls return `trades.page`; follow `page.next_cursor` while
`page.has_more` is true, or let `iter_trades` do it:

```python
seen = {}
for event in client.iter_trades("2222", "2026-11-22"):
    seen[event.trade_seq] = event  # the tape can repeat a print; keep the later copy
```

`after_seq` returns only prints with a greater `trade_seq`. It requires `date` and is
a filter, not a cursor. This is the recent tape, not official session volume.

CLI:

```bash
sahmk trades 2222 --limit 20
sahmk trades 2222 --date 2026-11-22 --after-seq 204505
sahmk stream-trades 2222,1120
```

## Portfolios

Portfolio methods return the API's JSON as plain dicts. Every plan can use them;
limits are Free 1 portfolio and 30 performance days, Starter 3 and 365, Pro 10 and
1095, Business 50 with no day cap, Enterprise by agreement.

```python
pf = client.create_portfolio("Core")
client.create_portfolio_transaction(pf["id"], "deposit", 10000, idempotency_key="dep-1")
client.create_portfolio_transaction(
    pf["id"], "buy", 2660, symbol="2222", quantity=100, unit_price_sar=26.6,
    idempotency_key="buy-2222-1",
)
print(client.portfolio_summary(pf["id"]))
print(client.portfolio_performance(pf["id"], days=30))

# Reconcile to target holdings: dry run first, then apply with the plan token.
target = [{"symbol": "2222", "quantity": 150, "avg_cost_sar": 26.4}]
preview = client.set_portfolio_holdings(pf["id"], target, scope="partial", cash_policy="auto_fund")
client.set_portfolio_holdings(
    pf["id"], target, scope="partial", cash_policy="auto_fund",
    dry_run=False, plan_token=preview["plan"]["plan_token"],
)
```

The ledger is append-only by `executed_at`; a backdated entry is rejected. Only the
latest transaction can be reversed (`reverse_portfolio_transaction`). For an atomic
batch, use `create_portfolio_transactions(portfolio_id, transactions, batch_idempotency_key)`.

## Webhooks and Alerts (Pro+)

An alert fires when its condition is met during trading hours and is delivered to a
webhook, an email address, or WhatsApp. These methods return plain dicts.

```python
hook = client.create_webhook("https://example.com/sahmk-hook", name="Production")
secret = hook["signing_secret"]   # shown once; verifies the X-SAHMK-Signature header

alert = client.create_alert("price_above", 30, symbol="2222", webhook_id=hook["id"])
client.create_alert(
    "price_below", 25, symbol="2222",
    destination={"type": "email", "email": "you@example.com", "locale": "en"},
)

client.alerts()                    # active alerts; status="triggered" or "paused" for the rest
client.delete_alert(alert["id"])
client.delete_webhook(hook["id"])  # also deletes the alerts that deliver to it
```

SAHMK POSTs a verification challenge to a new webhook URL. If the URL did not answer
with 200, the response carries a `warning`; call `verify_webhook(id)` to retry;
it raises `SahmkError` while the endpoint still fails. `test_webhook(id)` sends a signed
test event and raises `SahmkError` when the endpoint does not answer 2xx.

`alert_symbol_context(["2222", "1120"])` returns the current price, daily price limit and
20-day average volume and value for each symbol, to help choose a threshold.

## WebSocket Streaming (Pro+)

```python
import asyncio
from sahmk import SahmkClient

client = SahmkClient("your_api_key")

async def on_quote(msg):
    print(f"{msg['symbol']}: {msg['data']['price']}")

asyncio.run(client.stream(["2222", "1120"], on_quote=on_quote))
```

Depth streaming uses a dedicated channel:

```python
async def on_depth(msg):
    print(f"{msg['symbol']}: {msg['best_bid']} / {msg['best_ask']}")

asyncio.run(client.stream_depth(["2222"], on_depth=on_depth, levels=5))
```

Trades streaming also uses a dedicated channel:

```python
async def on_trade(msg):
    print(f"{msg['symbol']}: {msg['price']} x {msg['quantity']} side={msg.get('side') or '-'}")

async def on_snapshot(msg):
    print(f"snapshot {msg['symbol']}: {msg['count']} events")

asyncio.run(
    client.stream_trades(["2222"], on_trade=on_trade, on_snapshot=on_snapshot)
)
```

The streaming client auto-reconnects with exponential backoff + jitter and
resubscribes symbols after reconnect.

Runtime behavior:

- Authentication close code: `4401` (non-retryable)
- Entitlement / plan / inactive / unverified close code: `4403` (non-retryable)
- Invalid JSON / unknown action returns `type="error"` while socket stays open
- Active subscriptions are per-connection; the SDK automatically resubscribes after reconnect
- Subscriptions are chunked by the server's `connected.limits.max_symbols_per_call` when it sends one

For a production-style long-running process (logging, graceful shutdown, reconnect
visibility, and automatic resubscribe behavior), see:

- [examples/websocket_stream.py](https://github.com/sahmk-sa/sahmk-python/blob/main/examples/websocket_stream.py)

Changelog: [CHANGELOG.md](https://github.com/sahmk-sa/sahmk-python/blob/main/CHANGELOG.md)

## License

MIT — see [LICENSE](https://github.com/sahmk-sa/sahmk-python/blob/main/LICENSE)
