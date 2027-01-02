# Changelog

All notable changes to the `sahmk` Python SDK will be documented in this file.

This project follows [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.6.0] — 2027-01-02

### Added

- `market_status()` and `sahmk market status`: whether the market is open, the current session,
  and when it next opens and closes. All plans.

## [1.5.0] — 2027-01-01

### Fixed

- Sector names were always `None`. `Company.sector`, `CompareRow.sector`, `Sector.name` and
  `Sector.name_en` now read the names the API sends. `Sector.name` is the Arabic name, as
  elsewhere in the package. `Company.industry` and `Sector.id` stay `None`: the API sends neither.

### Added

- `sector_name` and `sector_name_ar` on `Company`, `CompareRow` and `Sector`; `market_id` on
  `Company` and `CompareRow`; `security_type` and `isin` on `Company`; `event_date` on `Event`.

### Changed

- The `sahmk` command names itself in the `User-Agent` header (`sahmk-cli/…`), before the package name.

## [1.4.0] — 2026-12-29

### Added

- `HistoricalResponse` carries `total`, `limit`, `offset` and `has_more`. Bars come oldest
  first, 500 per call by default, so when `has_more` is true the latest bars are missing.
  Before, this was only visible in `.raw`.
- `corporate_actions(symbol, type=...)` and `sahmk corporate-actions`: completed bonus issues
  and share splits, with the share counts before and after. Starter and above.
- `test_webhook(id)` sends a signed test event to a webhook. Pro and above.
- `alert_symbol_context(symbols)` returns the price, daily limit and average volume figures
  that help choose an alert threshold. Pro and above.

### Docs

- README shows how to page through a long `historical()` range, and no longer mentions
  `page.complete_official_volume`, which the API has deprecated.

## [1.3.0] — 2026-12-11

### Added

- `Company` carries the listing fields `/company` now returns on every plan: `listing_status`,
  `listing_date` (first session on the exchange, through a market transfer),
  `market_listing_date`, `delisted_on` (last session listed; the last trade can be earlier), `inactive_reason`
  (`"transferred"`, `"merged"` or `"delisted"`) and `related_symbols`, a list of
  `RelatedSymbol` (`symbol`, `market`, `relationship`, `effective_date`). A company that moved
  from Nomu to the Main Market lists its old symbol as `TRANSFERRED_FROM`.
- `companies(include_inactive=True)` and `sahmk companies --include-inactive` also list
  delisted and transferred symbols, with `status` `"delisted"`. Starter and above.

## [1.2.1] — 2026-12-10

### Fixed

- `stream()` no longer splits a single string symbol into characters:
  `stream("2222")` now subscribes to `2222`, not `2`, `2`, `2`, `2`.
- Arabic-Indic and Persian digits in symbols (for example `٢٢٢٢`) are converted to ASCII
  digits before the request, so they no longer fail with `400 Unknown symbol`. This applies
  to every method that takes a symbol, including symbols nested in portfolio
  transactions and holdings, `create_alert`, and the three `stream*` methods.

## [1.2.0] — 2026-12-10

### Added

- `company(data_mode=...)` and `historical(data_mode=...)`. With `"delayed"`, `company`
  returns the delayed `current_price`, and intraday `historical` returns only bars that
  closed at least 15 minutes ago.

## [1.1.0] — 2026-12-09

### Added

- `dividends(offset=...)` and `sahmk dividends --offset`, with `total`, `limit`, `offset`
  and `has_more` on `DividendsResponse`, to page through histories longer than 50 rows.

## [1.0.0] — 2026-12-07

First stable release. From 1.0 the public API follows semantic versioning: breaking
changes only arrive in a new major version.

### Added

- Webhooks and alerts: `webhooks`, `create_webhook`, `verify_webhook`, `delete_webhook`,
  `alerts`, `alert`, `create_alert`, `move_alert` and `delete_alert`.
- `data_mode` (`"realtime"` or `"delayed"`) on `quote`, `quotes`, `market_summary`,
  `gainers`, `losers`, `volume_leaders`, `value_leaders` and `sectors`.
- `events(type=..., importance=..., offset=...)`.
- `dividends(limit=..., representation=...)`.
- `financials(limit=...)`, `ratios(include_partial=...)` and `compare(strict=...)`.
- Type hints on every `SahmkClient` method, and a `py.typed` marker so type checkers
  use them.
- `SahmkClient` works as a context manager and has `close()`.
- Requests send `User-Agent: sahmk-python/<version>`.
- CLI: `sahmk companies`, `sahmk --version`, `sahmk dividends --limit`, and
  `sahmk events --type --importance --offset`.

### Changed

- `events(importance=...)` accepts `critical`, `important` or `regular` and raises
  `ValueError` for anything else, instead of returning an empty list.
- PyPI classifier updated from "4 - Beta" to "5 - Production/Stable".
- Python 3.13 is tested and listed.

### Removed

- `ROADMAP.md`. This changelog is the record of what shipped.

## [0.23.0] — 2026-12-07

### Added

- Full statement lines on `financials()` rows. `IncomeStatement`, `BalanceSheet` and
  `CashFlow` gain the lines the API now returns, for example `cost_of_revenue`, `ebitda`,
  `finance_costs`, `zakat_and_income_tax`, `basic_eps`, `cash_and_cash_equivalents`,
  `inventories`, `total_current_assets`, `long_term_debt`, `total_equity`,
  `capital_expenditures` and `dividends_paid`, plus the bank lines such as
  `net_interest_income`, `customer_deposits` and `loans_and_financing_net`.
- `FinancialsResponse.statement_template` (`"general"`, `"bank"`, `"insurance"`) says which
  lines a company's rows carry. `currency` is always `"SAR"`; `reporting_currency` is the
  currency the company files in.
- Statement rows expose `statement_period`, `fiscal_year` and `fiscal_quarter`.

Costs and expenses are positive amounts. Cash flow lines are signed, with outflows
negative. A line is `None` when it is not reported or does not apply.

### Changed

- `stockholders_equity` is now the equity attributable to shareholders of the parent in
  every period. For companies with a minority interest, some periods previously held total
  equity; those values are lower now. Use `total_equity` for equity including
  non-controlling interests.

## [0.22.0] — 2026-12-06

### Added

- `Event.source`: the official announcement an event was built from, as
  `{"name": "Saudi Exchange" | "Capital Market Authority", "url": ...}`. `None` when the
  event has no official announcement.

## [0.21.2] — 2026-12-06

### Docs

- `companies()` docstring and README: accumulated-loss status comes from the Saudi Exchange
  list of companies with accumulated losses and company disclosures. A company not on the
  list is `"not_flagged"`; `"unknown"` means neither source covers it. `source` can be
  `"saudi_exchange"` or `"company_disclosure"`.

## [0.21.1] — 2026-12-05

### Docs

- `historical()` docstring and `sahmk historical --adjustment` help describe `capital` and
  `none` by what they mean: `capital` is adjusted for bonus shares, stock splits and rights
  issues, without deducting cash dividends; `none` is prices as traded.

## [0.21.0] — 2026-12-05

### Added

- `HistoricalResponse.adjustment`: the series the API served, `"capital"` or `"none"`.
  Intraday bars are always `"none"` (as traded), whatever was requested.

### Docs

- `historical()` docstring and `sahmk historical --adjustment` help now say the same thing:
  cash dividends are not removed, `adjusted_close` is the capital-adjusted close either way,
  daily/weekly/monthly only, and an unavailable symbol returns HTTP 422
  `UNADJUSTED_UNAVAILABLE`.

## [0.20.0] — 2026-12-05

### Added

- `companies(accumulated_losses="not_applicable")`. ETFs, closed-end funds and Sukuk
  now carry `status: "not_applicable"` instead of `"unknown"`, and the `"unknown"` filter
  no longer returns them.

### Changed

- Weekly bars (`interval="1w"`) follow the Saudi trading week, Sunday to Thursday
  (Saturday to Wednesday before 30 June 2013), and are dated by the week's last session.
  They used to run Monday to Sunday, so a Sunday session was grouped with the week
  before. This is a server-side change; bar dates in existing results move.

### Docs

- `companies()` docstring and README: `"unknown"` means no disclosure in the last 12
  months and is not the same as unflagged. The filter value is case-insensitive.

## [0.19.0] — 2026-12-04

### Added

- `companies(..., accumulated_losses=...)` filters the directory by accumulated-loss
  status (`"flagged"`, `"not_flagged"`, `"unknown"`) or band (`"20_35"`, `"35_50"`,
  `"50_plus"`). Each result now carries `screening.accumulated_losses` with `status`
  and `band`; Starter and above also get `percent_of_capital`, `as_of` and `source`.
  `screening.shariah` is reserved and is `None` for now.

## [0.18.0] — 2026-11-29

### Added

- `historical(..., adjustment=...)` and `sahmk historical --adjustment`. `"capital"`
  (the default) is adjusted for bonus shares, stock splits, and rights issues; cash
  dividends are not deducted. `"none"` is prices as traded, with no adjustment. The bars have the same fields either way,
  and `adjusted_close` is the capital-adjusted close in both. Daily, weekly, and monthly
  bars only; intraday bars are as traded. A symbol whose unadjusted history is not
  available yet returns `UNADJUSTED_UNAVAILABLE` (HTTP 422).

## [0.17.1] — 2026-11-26

### Added

- `Quote.trade_count`, `Quote.bid_size`, `Quote.ask_size`.
- `BatchQuote.value` and `BatchQuote.trade_count`.
- `OHLCV.trade_count` (daily, weekly, monthly and intraday bars). `number_of_trades`
  stays as the older name and carries the same value.
- `MarketSummary.value` and `MarketSummary.trade_count`.

All of these were already in the API response and reachable through `.raw` or
`obj["field"]`; they are now typed attributes. `None` means the count is not available.

## [0.17.0] — 2026-11-26

### Added

- Portfolio methods: `portfolios`, `portfolio`, `create_portfolio`,
  `update_portfolio`, `delete_portfolio`, `portfolio_transactions`,
  `create_portfolio_transaction`, `create_portfolio_transactions` (atomic batch),
  `reverse_portfolio_transaction`, `portfolio_summary`, `portfolio_performance`,
  and `set_portfolio_holdings` (dry run, then apply with `plan_token`).
- Trades session recovery: `client.trades(symbol, date=..., after_seq=..., cursor=...)`,
  a typed `TradesPage` on `TradesResponse.page`, and `client.iter_trades(symbol, date)`
  to walk a session. CLI: `sahmk trades --date --after-seq --cursor`.
- `TradeEvent.trade_seq`.
- `client.historical(..., limit=..., offset=...)` and CLI `--limit` / `--offset`.
- `SahmkError.errors` holds per-field validation messages when the API sends them.

### Changed

- Historical intervals follow the API's canonical tokens: `1min`, `5min`, `15min`,
  `30min`, `60min`, `1d`, `1w`, `1mo`. The CLI `--interval` accepts them plus the
  legacy aliases `30m`, `60m`, and `1m` (one month). Exported as
  `sahmk.client.HISTORICAL_INTERVALS` and `HISTORICAL_INTERVAL_ALIASES`.
- Any 2xx response is accepted. An empty or 204 response returns `None`.
- Writes (POST, PATCH, DELETE) are retried only on 429. A write that timed out or
  got a 5xx is raised instead of being sent again. Reads keep the previous retry
  behavior.

## [0.16.0] — 2026-08-25

### Changed

- Trades carry an optional `side` (`"buy"`, `"sell"`, or `None`) on `TradeEvent`,
  in REST responses, and in WebSocket trade and snapshot messages.

## [0.15.0] — 2026-08-04

### Changed

- Default REST and WebSocket hosts now use `api.sahmk.sa` instead of
  `app.sahmk.sa`. Path shapes are unchanged (`/api/v1/`, `/ws/v1/`).
- `app.sahmk.sa` remains fully supported via `SahmkClient(base_url=...)` and
  the CLI `--base-url` flag.

## [0.14.0] — 2026-07-29

### Added

- Live trades REST support via `client.trades(symbol, limit=...)` and typed
  `TradesResponse` / `TradeEvent` / `TradesSummary` models.
- Dedicated trades WebSocket streaming via `client.stream_trades(...)` on
  `/ws/v1/market/trades/` (`trade` + `trades_snapshot` callbacks).
- CLI commands `sahmk trades` and `sahmk stream-trades`.
- Examples: `examples/trades.py` and `examples/websocket_trades.py`.

## [0.13.1] — 2026-07-25

### Changed

- README now links the market-depth entitlement request flow to the
  [realtime-access dashboard](https://www.sahmk.sa/developers/dashboard/realtime-access).

## [0.13.0] — 2026-07-24

### Added

- Market depth REST support via `client.depth(symbol, levels=...)` and typed `MarketDepth` / `DepthLevel` models.
- Dedicated depth WebSocket streaming via `client.stream_depth(...)` on `/ws/v1/market/depth/`.
- CLI commands `sahmk depth` and `sahmk stream-depth`.
- Examples: `examples/depth.py` and `examples/websocket_depth.py`.

## [0.12.1] — 2026-07-10

### Changed

- Typed models accept both the older and the current response shapes:
  - batch quotes read `resolution.not_found` and `resolution.ambiguous` when top-level `unknown`/`ambiguous` are absent
  - historical reads top-level intraday metadata fields into `metadata` when the nested object is omitted
  - analytics models accept both `rows` and `ratios`/`results` list keys.
- CLI adds `ratios` and `compare` commands with `--history`, `--period`, and `--metrics`.

## [0.12.0] — 2026-07-10

### Changed

- `financials()` no longer accepts `include_quality`. It accepts `type`, `period`, `statement_period`, `history`, `metrics`, `result`, and `include_partial`.

## [0.11.0] — 2026-05-31

### Changed

- `historical()` and `sahmk historical` accept `30m` and `60m` intervals in addition to `1d`, `1w`, and `1m`.
- Historical models add an optional `metadata` object (`interval`, `source`, `is_intraday`, `is_final`, `partial`, `latest_bar_at`) and optional intraday bar fields (`number_of_trades`, `is_final`, `partial`). Daily, weekly, and monthly responses parse as before.
- Docs describe which intervals and ranges each plan includes. A request outside the plan returns `403 PLAN_LIMIT` from the API; the SDK does not block it first.

## [0.10.0] — 2026-05-29

### Added

- A WebSocket example for long-running processes: structured logging, graceful shutdown, reconnect visibility, and automatic resubscribe.

### Changed

- WebSocket streaming now applies jitter to reconnect backoff delays to reduce synchronized reconnect spikes.
- Subscriptions are sent in chunks sized by the limits the server announces in its `type="connected"` message (for example `max_symbols_per_call`), when it sends them.
- Streaming docs cover close codes, per-connection subscription state, and `type="error"` messages that leave the socket open.

### Fixed

- A clean close from the server is now treated as a disconnect and reconnected, so a long-running stream survives a server restart.
- Close code handling now correctly treats `4401` (authentication failure) and `4403` (entitlement/plan/account access failure) as non-retryable stream errors.

## [0.9.3] — 2026-05-03

### Changed

- docs: clarify official distribution channels (GitHub + PyPI only)

## [0.9.2] — 2026-04-30

### Changed

- Docs and examples match the API responses:
  - `financials` responses do not include `meta`
  - analytics `meta` remains minimal (`period`, `metrics`, `warnings`)

## [0.9.1] — 2026-04-30

### Fixed

- Analytics endpoint paths corrected:
- `ratios()` now calls `GET /analytics/ratios/{symbol}/`
- `compare()` now calls `GET /analytics/compare/`
- Analytics methods return the API response as-is:
  - ratios: `symbol`, `ratios`, `meta`
  - compare: `results`, `count`, `meta`

## [0.9.0] — 2026-04-30

### Added

- Add analytics ratios and compare endpoints; enhance financials query params.
- New `ratios(symbol, history="latest", period="annual", metrics="core")` client method
- New `compare(symbols, metrics="core")` client method with support for symbol lists and comma-separated symbol strings
- New typed analytics models: `RatioRow`, `RatiosResponse`, `CompareRow`, and `CompareResponse`

### Changed

- `financials()` now accepts optional query kwargs: `type`, `period`, `statement_period`, `history`, `metrics`, `result`, `include_quality`, and `include_partial`
- When both `period` and `statement_period` are provided to `financials()`, `period` takes precedence
- README now includes financials analytics examples for `financials`, `ratios`, and `compare`

## [0.8.0] — 2026-04-24

### Added

- New `companies()` SDK method for canonical symbol discovery via `GET /companies/`, with support for `search`, `market`, `limit`, and `offset`
- README examples for symbol and name search, market filtering, and offset-based pagination before calling `quote()`/`company()`

### Changed

- Company directory market filter now uses the same normalization rules as market endpoints (`TASI`/`NOMU`, `NOMUC` alias to `NOMU`)
- API reference docs now include `GET /companies/` as the symbol discovery endpoint

### Fixed

- Client-side pagination validation for company discovery now enforces `limit > 0` and `offset >= 0` before request dispatch

## [0.7.0] — 2026-04-18

### Added

- `quote()` and `quotes()` accept symbols, Arabic names, English names, and aliases
- New typed resolution metadata: `IdentifierResolution`, `Quote.requested_identifier`, `Quote.resolved_symbol`, `Quote.resolution`, plus batch-level `resolved`, `ambiguous`, and `unknown`
- New resolution-focused exceptions: `SahmkIdentifierResolutionError`, `SahmkAmbiguousIdentifierError`, and `SahmkUnknownIdentifierError`

### Changed

- `quotes()` sends the `identifiers` parameter and falls back to `symbols` when the API rejects it
- Resolution exceptions keep the API's `status_code` and `error_code`
- Quote docs and examples now explicitly show both classic symbol usage and identifier-based usage

## [0.6.2] — 2026-04-12

### Added

- Market endpoints now accept optional `index` in SDK methods and CLI (`--index`) for `TASI`/`NOMU`, with `NOMUC` alias normalized to `NOMU`
- New `SahmkInvalidIndexError` for clear handling of invalid market index usage (`INVALID_INDEX`)
- Market typed response models now expose top-level `index` and `is_delayed` fields

### Changed

- Market method docs and examples cover index scoping and the `is_delayed` flag

## [0.6.1] — 2026-04-02

### Fixed

- **CLI `--compact` flag** now works in both positions: `sahmk --compact quote 2222` and `sahmk quote 2222 --compact` (previously only the first form worked)
- **Non-JSON 200 responses** (e.g. proxy HTML errors) are now wrapped in `SahmkError` instead of raising a raw `ValueError`
- **`on_reconnect` docstring** corrected — it fires before a reconnect attempt (after backoff delay), not after a successful reconnection
- **`quotes([])` guard** — calling `quotes()` with an empty list now raises `ValueError` immediately instead of sending an invalid request

### Changed

- **PyPI classifier** updated from "3 - Alpha" to "4 - Beta"

## [0.6.0] — 2026-04-02

### Added

- **CLI: `company` command** — `sahmk company 2222` to get company info
- **CLI: `financials` command** — `sahmk financials 2222` for financial statements
- **CLI: `dividends` command** — `sahmk dividends 2222` for dividend history
- **CLI: `events` command** — `sahmk events --symbol 2222 --limit 10` for stock events
- **CLI: `stream` command** — `sahmk stream 2222,1120` for real-time WebSocket streaming with auto-reconnect; outputs JSON lines to stdout, status/errors to stderr; stop with Ctrl+C

### Changed

- CLI now covers all SDK endpoints (previously only quote, quotes, market, historical)
- Stream command outputs each quote as a single JSON line for easy piping/parsing

## [0.5.0] — 2026-04-02

### Added

- **Typed response models** — all client methods now return typed dataclass objects (e.g., `Quote`, `Company`, `HistoricalResponse`, `FinancialsResponse`, `DividendsResponse`, `EventsResponse`, `MarketSummary`, etc.) with IDE autocompletion and attribute access
- **Full backwards compatibility** — all typed models support dict-style `[]` access, `.get()`, `.keys()`, `.values()`, `.items()`, and `in` checks; existing code using `result["price"]` continues to work unchanged
- **`.raw` attribute** — every model exposes the original API response dict via `.raw` for cases where you need the full untyped data
- **Nested typed models** — complex responses have properly typed sub-objects (e.g., `Quote.liquidity` returns a `Liquidity` object, `Company.fundamentals` returns a `Fundamentals` object)
- **Plan-aware models** — `Company` model gracefully handles tiered responses (Free: basic fields, Starter: +fundamentals, Pro: +technicals/valuation/analysts) with `None` for unavailable sections

### Changed

- All client methods (`quote()`, `quotes()`, `historical()`, `market_summary()`, `gainers()`, `losers()`, `volume_leaders()`, `value_leaders()`, `sectors()`, `company()`, `financials()`, `dividends()`, `events()`) now return typed model instances instead of plain dicts
- CLI output is unchanged: commands print the API's JSON

## [0.4.0] — 2026-04-02

### Added

- **Automatic retries** for transient failures — 429 (rate limit) and 5xx (server errors) are retried with exponential backoff (default: 3 attempts, delays of 0.5s → 1s → 2s)
- **`Retry-After` header support** — 429 responses with a `Retry-After` header use the server-specified wait time instead of computed backoff
- **`SahmkRateLimitError`** — new exception subclass of `SahmkError` with rate-limit metadata: `retry_after`, `rate_limit`, `rate_remaining`, `rate_reset` (from API response headers)
- **Configurable retry behavior** — `SahmkClient(retries=3, backoff_factor=0.5, retry_on_timeout=True)` with sensible defaults
- **Timeout retry support** — request timeouts can optionally be retried (enabled by default)

### Changed

- `SahmkClient.__init__()` now accepts `retries`, `backoff_factor`, and `retry_on_timeout` keyword arguments (all optional, backwards-compatible)
- 4xx client errors (400, 401, 403, 404) are never retried — only 429 and 5xx trigger retry logic
- Network errors (`ConnectionError`, etc.) are raised immediately and never retried (only timeouts are retried when `retry_on_timeout=True`)

### Fixed

- Rate limit errors now provide structured metadata instead of a generic message

## [0.3.0] — 2026-04-02

### Added

- **WebSocket auto-reconnect** — the streaming client now automatically reconnects on disconnect with exponential backoff (1s → 2s → 4s … capped at 60s by default)
- **Automatic resubscription** — all symbols are resubscribed after a successful reconnect, no developer action needed
- **`on_disconnect` callback** — optional async callback that fires when the connection drops, receives a reason string
- **`on_reconnect` callback** — optional async callback that fires before a reconnect attempt, receives the attempt number
- **Configurable reconnect behavior** — `max_reconnect_attempts` (0 = unlimited, -1 = disabled), `initial_reconnect_delay`, `max_reconnect_delay`
- **Error surfacing** — WebSocket errors are now logged via `logging` when no `on_error` callback is provided, preventing silent failures
- **`SahmkError` re-exported** from `sahmk` package for convenience (`from sahmk import SahmkError`)
- This `CHANGELOG.md` file

### Changed

- WebSocket `stream()` method now accepts additional keyword arguments for reconnect configuration; all new parameters are optional and backwards-compatible
- Auth errors (`SahmkError`) during streaming are raised immediately and never retried

### Fixed

- WebSocket errors received during streaming are no longer silently dropped when no `on_error` callback is provided — they are now logged as warnings

## [0.2.1] — 2026-03-01

### Fixed

- Minor packaging and metadata improvements

## [0.2.0] — 2026-02-15

### Added

- CLI command: `sahmk`
- CLI subcommands: `quote`, `quotes`, `market`, `historical`
- API key support via `--api-key` flag or `SAHMK_API_KEY` environment variable
- `--compact` flag for compact JSON output

## [0.1.0] — 2026-01-20

### Added

- Core REST client for all SAHMK API endpoints (quotes, market, company, historical, financials, dividends, events)
- WebSocket streaming support (Pro+ plan)
- Published on PyPI as `sahmk`
- MIT license
