"""Typed response models for the SAHMK API.

These models provide IDE autocompletion and type safety while preserving full
backwards compatibility — every model supports dict-style access via [] and
exposes the original API response as the `raw` attribute.

All fields are Optional because the API may return different fields depending
on the subscription plan and data availability.
"""

from __future__ import annotations

from dataclasses import dataclass, field, fields as dataclass_fields
from typing import Any, Dict, List, Literal, Optional


def _dict_or_empty(value: Any) -> Dict[str, Any]:
    """Return value when it is a dict, otherwise an empty dict."""
    return value if isinstance(value, dict) else {}


class _DictAccessMixin:
    """Enables dict-style access on dataclass instances for backwards compat.

    Delegates [] lookups and .get() to the `raw` dict so that existing code
    like ``quote["price"]`` continues to work.
    """

    raw: Dict[str, Any]

    def __getitem__(self, key):
        return self.raw[key]

    def __contains__(self, key):
        return key in self.raw

    def get(self, key, default=None):
        return self.raw.get(key, default)

    def keys(self):
        return self.raw.keys()

    def values(self):
        return self.raw.values()

    def items(self):
        return self.raw.items()


# ---------------------------------------------------------------------------
# Quote
# ---------------------------------------------------------------------------


@dataclass
class IdentifierResolution(_DictAccessMixin):
    """Resolution metadata for identifier-capable quote endpoints."""

    input: Optional[str] = None
    requested_identifier: Optional[str] = None
    symbol: Optional[str] = None
    name: Optional[str] = None
    name_en: Optional[str] = None
    match_type: Optional[str] = None
    matched_by: Optional[str] = None
    confidence: Optional[float] = None
    is_exact: Optional[bool] = None
    candidates: List[Dict[str, Any]] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IdentifierResolution":
        return cls(
            input=data.get("input"),
            requested_identifier=data.get("requested_identifier") or data.get("identifier") or data.get("input"),
            symbol=data.get("symbol") or data.get("resolved_symbol"),
            name=data.get("name"),
            name_en=data.get("name_en"),
            match_type=data.get("match_type"),
            matched_by=data.get("matched_by"),
            confidence=data.get("confidence"),
            is_exact=data.get("is_exact"),
            candidates=data.get("candidates", []),
            raw=data,
        )


@dataclass
class Liquidity(_DictAccessMixin):
    """Money-flow data embedded in a quote."""

    inflow_value: Optional[float] = None
    inflow_volume: Optional[int] = None
    inflow_trades: Optional[int] = None
    outflow_value: Optional[float] = None
    outflow_volume: Optional[int] = None
    outflow_trades: Optional[int] = None
    net_value: Optional[float] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Liquidity":
        return cls(
            inflow_value=data.get("inflow_value"),
            inflow_volume=data.get("inflow_volume"),
            inflow_trades=data.get("inflow_trades"),
            outflow_value=data.get("outflow_value"),
            outflow_volume=data.get("outflow_volume"),
            outflow_trades=data.get("outflow_trades"),
            net_value=data.get("net_value"),
            raw=data,
        )


@dataclass
class Quote(_DictAccessMixin):
    """A single stock quote from GET /quote/{symbol}/."""

    symbol: Optional[str] = None
    requested_identifier: Optional[str] = None
    resolved_symbol: Optional[str] = None
    resolution: Optional[IdentifierResolution] = None
    name: Optional[str] = None
    name_en: Optional[str] = None
    price: Optional[float] = None
    change: Optional[float] = None
    change_percent: Optional[float] = None
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    previous_close: Optional[float] = None
    volume: Optional[int] = None
    value: Optional[float] = None
    trade_count: Optional[int] = None
    bid: Optional[float] = None
    ask: Optional[float] = None
    bid_size: Optional[int] = None
    ask_size: Optional[int] = None
    liquidity: Optional[Liquidity] = None
    updated_at: Optional[str] = None
    is_delayed: Optional[bool] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Quote":
        liq_data = data.get("liquidity")
        liq = Liquidity.from_dict(liq_data) if isinstance(liq_data, dict) else None
        resolution_data = data.get("resolution")
        if not isinstance(resolution_data, dict):
            has_resolution_hint = any(
                key in data
                for key in (
                    "requested_identifier",
                    "identifier",
                    "resolved_symbol",
                    "match_type",
                    "matched_by",
                )
            )
            if has_resolution_hint:
                resolution_data = {
                    "input": data.get("requested_identifier") or data.get("identifier"),
                    "requested_identifier": (data.get("requested_identifier") or data.get("identifier")),
                    "symbol": data.get("resolved_symbol") or data.get("symbol"),
                    "name": data.get("name"),
                    "name_en": data.get("name_en"),
                    "match_type": data.get("match_type"),
                    "matched_by": data.get("matched_by"),
                    "confidence": data.get("confidence"),
                    "is_exact": data.get("is_exact"),
                }
        resolution = IdentifierResolution.from_dict(resolution_data) if isinstance(resolution_data, dict) else None
        return cls(
            symbol=data.get("symbol"),
            requested_identifier=data.get("requested_identifier") or data.get("identifier"),
            resolved_symbol=data.get("resolved_symbol") or data.get("symbol"),
            resolution=resolution,
            name=data.get("name"),
            name_en=data.get("name_en"),
            price=data.get("price"),
            change=data.get("change"),
            change_percent=data.get("change_percent"),
            open=data.get("open"),
            high=data.get("high"),
            low=data.get("low"),
            previous_close=data.get("previous_close"),
            volume=data.get("volume"),
            value=data.get("value"),
            trade_count=data.get("trade_count"),
            bid=data.get("bid"),
            ask=data.get("ask"),
            bid_size=data.get("bid_size"),
            ask_size=data.get("ask_size"),
            liquidity=liq,
            updated_at=data.get("updated_at"),
            is_delayed=data.get("is_delayed"),
            raw=data,
        )


@dataclass
class BatchQuote(_DictAccessMixin):
    """A quote item from the batch GET /quotes/ response."""

    symbol: Optional[str] = None
    requested_identifier: Optional[str] = None
    resolved_symbol: Optional[str] = None
    resolution: Optional[IdentifierResolution] = None
    name: Optional[str] = None
    name_en: Optional[str] = None
    price: Optional[float] = None
    change: Optional[float] = None
    change_percent: Optional[float] = None
    volume: Optional[int] = None
    value: Optional[float] = None
    trade_count: Optional[int] = None
    net_liquidity: Optional[float] = None
    updated_at: Optional[str] = None
    is_delayed: Optional[bool] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BatchQuote":
        resolution_data = data.get("resolution")
        if not isinstance(resolution_data, dict):
            has_resolution_hint = any(
                key in data
                for key in (
                    "requested_identifier",
                    "identifier",
                    "resolved_symbol",
                    "match_type",
                    "matched_by",
                )
            )
            if has_resolution_hint:
                resolution_data = {
                    "input": data.get("requested_identifier") or data.get("identifier"),
                    "requested_identifier": (data.get("requested_identifier") or data.get("identifier")),
                    "symbol": data.get("resolved_symbol") or data.get("symbol"),
                    "name": data.get("name"),
                    "name_en": data.get("name_en"),
                    "match_type": data.get("match_type"),
                    "matched_by": data.get("matched_by"),
                    "confidence": data.get("confidence"),
                    "is_exact": data.get("is_exact"),
                }
        resolution = IdentifierResolution.from_dict(resolution_data) if isinstance(resolution_data, dict) else None
        return cls(
            symbol=data.get("symbol"),
            requested_identifier=data.get("requested_identifier") or data.get("identifier"),
            resolved_symbol=data.get("resolved_symbol") or data.get("symbol"),
            resolution=resolution,
            name=data.get("name"),
            name_en=data.get("name_en"),
            price=data.get("price"),
            change=data.get("change"),
            change_percent=data.get("change_percent"),
            volume=data.get("volume"),
            value=data.get("value"),
            trade_count=data.get("trade_count"),
            net_liquidity=data.get("net_liquidity"),
            updated_at=data.get("updated_at"),
            is_delayed=data.get("is_delayed"),
            raw=data,
        )


@dataclass
class BatchQuotesResponse(_DictAccessMixin):
    """Response from GET /quotes/."""

    quotes: List[BatchQuote] = field(default_factory=list)
    count: Optional[int] = None
    resolved: List[IdentifierResolution] = field(default_factory=list)
    ambiguous: List[Dict[str, Any]] = field(default_factory=list)
    unknown: List[Dict[str, Any]] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BatchQuotesResponse":
        quotes = [BatchQuote.from_dict(q) for q in data.get("quotes", [])]
        resolution_data = data.get("resolution")
        if not isinstance(resolution_data, dict):
            resolution_data = {}
        resolved = [IdentifierResolution.from_dict(r) for r in data.get("resolved", []) if isinstance(r, dict)]
        ambiguous = data.get("ambiguous")
        if not isinstance(ambiguous, list):
            ambiguous = resolution_data.get("ambiguous", [])
        unknown = data.get("unknown")
        if not isinstance(unknown, list):
            not_found = resolution_data.get("not_found", [])
            unknown = not_found if isinstance(not_found, list) else []
        count = data.get("count")
        if not isinstance(count, int):
            count = len(quotes)
        return cls(
            quotes=quotes,
            count=count,
            resolved=resolved,
            ambiguous=ambiguous,
            unknown=unknown,
            raw=data,
        )


# ---------------------------------------------------------------------------
# Historical
# ---------------------------------------------------------------------------


@dataclass
class HistoricalMetadata(_DictAccessMixin):
    """Optional metadata block returned by historical endpoint."""

    interval: Optional[str] = None
    source: Optional[str] = None
    is_intraday: Optional[bool] = None
    is_final: Optional[bool] = None
    partial: Optional[bool] = None
    latest_bar_at: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "HistoricalMetadata":
        return cls(
            interval=data.get("interval"),
            source=data.get("source"),
            is_intraday=data.get("is_intraday"),
            is_final=data.get("is_final"),
            partial=data.get("partial"),
            latest_bar_at=data.get("latest_bar_at"),
            raw=data,
        )


@dataclass
class OHLCV(_DictAccessMixin):
    """A single OHLCV data point."""

    date: Optional[str] = None
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[int] = None
    adjusted_close: Optional[float] = None
    turnover: Optional[float] = None
    trade_count: Optional[int] = None
    number_of_trades: Optional[int] = None  # older name; same value as trade_count
    is_final: Optional[bool] = None
    partial: Optional[bool] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OHLCV":
        trade_count = data.get("trade_count")
        if trade_count is None:
            trade_count = data.get("number_of_trades")
        number_of_trades = data.get("number_of_trades")
        if number_of_trades is None:
            number_of_trades = trade_count
        return cls(
            date=data.get("date"),
            open=data.get("open"),
            high=data.get("high"),
            low=data.get("low"),
            close=data.get("close"),
            volume=data.get("volume"),
            adjusted_close=data.get("adjusted_close"),
            turnover=data.get("turnover"),
            trade_count=trade_count,
            number_of_trades=number_of_trades,
            is_final=data.get("is_final"),
            partial=data.get("partial"),
            raw=data,
        )


@dataclass
class HistoricalResponse(_DictAccessMixin):
    """Response from GET /historical/{symbol}/."""

    symbol: Optional[str] = None
    interval: Optional[str] = None
    from_date: Optional[str] = None
    to_date: Optional[str] = None
    count: Optional[int] = None
    metadata: Optional[HistoricalMetadata] = None
    # Series served: "capital" or "none". Intraday bars are always "none".
    adjustment: Optional[str] = None
    data: List[OHLCV] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)
    # Bars come oldest first, so when has_more is true the latest bars are missing.
    total: Optional[int] = None
    limit: Optional[int] = None
    offset: Optional[int] = None
    has_more: Optional[bool] = None

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "HistoricalResponse":
        points = [OHLCV.from_dict(p) for p in d.get("data", [])]
        metadata_data = d.get("metadata")
        if not isinstance(metadata_data, dict):
            has_top_level_meta = any(
                d.get(key) is not None
                for key in (
                    "source",
                    "is_intraday",
                    "is_final",
                    "partial",
                    "latest_bar_at",
                )
            )
            if has_top_level_meta:
                top_level_meta = {
                    "interval": d.get("interval"),
                    "source": d.get("source"),
                    "is_intraday": d.get("is_intraday"),
                    "is_final": d.get("is_final"),
                    "partial": d.get("partial"),
                    "latest_bar_at": d.get("latest_bar_at"),
                }
                metadata_data = top_level_meta
        return cls(
            symbol=d.get("symbol"),
            interval=d.get("interval"),
            from_date=d.get("from"),
            to_date=d.get("to"),
            count=d.get("count"),
            adjustment=d.get("adjustment"),
            metadata=(HistoricalMetadata.from_dict(metadata_data) if isinstance(metadata_data, dict) else None),
            data=points,
            raw=d,
            total=d.get("total"),
            limit=d.get("limit"),
            offset=d.get("offset"),
            has_more=d.get("has_more"),
        )


# ---------------------------------------------------------------------------
# Market
# ---------------------------------------------------------------------------


@dataclass
class MarketStatus(_DictAccessMixin):
    """Response from GET /market/status/."""

    session: Optional[str] = None
    is_open: Optional[bool] = None
    is_trading_day: Optional[bool] = None
    session_source: Optional[str] = None
    next_change: Optional[str] = None
    next_open: Optional[str] = None
    next_close: Optional[str] = None
    timezone: Optional[str] = None
    coverage: Optional[str] = None
    is_delayed: Optional[bool] = None
    delay_minutes: Optional[int] = None
    price_session: Optional[str] = None
    checked_at: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MarketStatus":
        return cls(
            session=data.get("session"),
            is_open=data.get("is_open"),
            is_trading_day=data.get("is_trading_day"),
            session_source=data.get("session_source"),
            next_change=data.get("next_change"),
            next_open=data.get("next_open"),
            next_close=data.get("next_close"),
            timezone=data.get("timezone"),
            coverage=data.get("coverage"),
            is_delayed=data.get("is_delayed"),
            delay_minutes=data.get("delay_minutes"),
            price_session=data.get("price_session"),
            checked_at=data.get("checked_at"),
            raw=data,
        )


@dataclass
class MarketSummary(_DictAccessMixin):
    """Response from GET /market/summary/."""

    timestamp: Optional[str] = None
    index: Optional[str] = None
    is_delayed: Optional[bool] = None
    index_value: Optional[float] = None
    index_change: Optional[float] = None
    index_change_percent: Optional[float] = None
    total_volume: Optional[int] = None
    value: Optional[float] = None
    trade_count: Optional[int] = None
    advancing: Optional[int] = None
    declining: Optional[int] = None
    unchanged: Optional[int] = None
    market_mood: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MarketSummary":
        return cls(
            timestamp=data.get("timestamp"),
            index=data.get("index"),
            is_delayed=data.get("is_delayed"),
            index_value=data.get("index_value"),
            index_change=data.get("index_change"),
            index_change_percent=data.get("index_change_percent"),
            total_volume=data.get("total_volume"),
            value=data.get("value"),
            trade_count=data.get("trade_count"),
            advancing=data.get("advancing"),
            declining=data.get("declining"),
            unchanged=data.get("unchanged"),
            market_mood=data.get("market_mood"),
            raw=data,
        )


@dataclass
class MarketMover(_DictAccessMixin):
    """A stock in gainers/losers/volume/value lists."""

    symbol: Optional[str] = None
    name: Optional[str] = None
    name_en: Optional[str] = None
    price: Optional[float] = None
    change: Optional[float] = None
    change_percent: Optional[float] = None
    volume: Optional[int] = None
    value: Optional[float] = None
    updated_at: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MarketMover":
        return cls(
            symbol=data.get("symbol"),
            name=data.get("name"),
            name_en=data.get("name_en"),
            price=data.get("price"),
            change=data.get("change"),
            change_percent=data.get("change_percent"),
            volume=data.get("volume"),
            value=data.get("value"),
            updated_at=data.get("updated_at"),
            raw=data,
        )


@dataclass
class MarketMoversResponse(_DictAccessMixin):
    """Response from gainers/losers/volume/value endpoints."""

    stocks: List[MarketMover] = field(default_factory=list)
    count: Optional[int] = None
    index: Optional[str] = None
    is_delayed: Optional[bool] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any], list_key: str = "stocks") -> "MarketMoversResponse":
        items = [MarketMover.from_dict(s) for s in data.get(list_key, [])]
        return cls(
            stocks=items,
            count=data.get("count"),
            index=data.get("index"),
            is_delayed=data.get("is_delayed"),
            raw=data,
        )


@dataclass
class Sector(_DictAccessMixin):
    """A sector from GET /market/sectors/.

    ``name`` is the Arabic name, or the English one when the API sends no
    Arabic name; ``name_en`` is the English name. The API sends no ``id``.
    """

    id: Optional[str] = None
    name: Optional[str] = None
    name_en: Optional[str] = None
    change_percent: Optional[float] = None
    avg_change_percent: Optional[float] = None
    volume: Optional[int] = None
    num_stocks: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)
    sector_name: Optional[str] = None
    sector_name_ar: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Sector":
        sector_name = data.get("sector_name")
        sector_name_ar = data.get("sector_name_ar")
        return cls(
            id=data.get("id"),
            name=data.get("name") or sector_name_ar or sector_name,
            name_en=data.get("name_en") or sector_name,
            sector_name=sector_name,
            sector_name_ar=sector_name_ar,
            change_percent=data.get("change_percent"),
            avg_change_percent=data.get("avg_change_percent"),
            volume=data.get("volume"),
            num_stocks=data.get("num_stocks"),
            raw=data,
        )


@dataclass
class SectorsResponse(_DictAccessMixin):
    """Response from GET /market/sectors/."""

    sectors: List[Sector] = field(default_factory=list)
    count: Optional[int] = None
    index: Optional[str] = None
    is_delayed: Optional[bool] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SectorsResponse":
        items = [Sector.from_dict(s) for s in data.get("sectors", [])]
        return cls(
            sectors=items,
            count=data.get("count"),
            index=data.get("index"),
            is_delayed=data.get("is_delayed"),
            raw=data,
        )


# ---------------------------------------------------------------------------
# Company
# ---------------------------------------------------------------------------


@dataclass
class Fundamentals(_DictAccessMixin):
    """Company fundamentals (Starter+ plan)."""

    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    forward_pe: Optional[float] = None
    eps: Optional[float] = None
    book_value: Optional[float] = None
    price_to_book: Optional[float] = None
    beta: Optional[float] = None
    shares_outstanding: Optional[int] = None
    float_shares: Optional[int] = None
    week_high: Optional[float] = None
    week_low: Optional[float] = None
    month_high: Optional[float] = None
    month_low: Optional[float] = None
    fifty_two_week_high: Optional[float] = None
    fifty_two_week_low: Optional[float] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Fundamentals":
        return cls(
            market_cap=data.get("market_cap"),
            pe_ratio=data.get("pe_ratio"),
            forward_pe=data.get("forward_pe"),
            eps=data.get("eps"),
            book_value=data.get("book_value"),
            price_to_book=data.get("price_to_book"),
            beta=data.get("beta"),
            shares_outstanding=data.get("shares_outstanding"),
            float_shares=data.get("float_shares"),
            week_high=data.get("week_high"),
            week_low=data.get("week_low"),
            month_high=data.get("month_high"),
            month_low=data.get("month_low"),
            fifty_two_week_high=data.get("fifty_two_week_high"),
            fifty_two_week_low=data.get("fifty_two_week_low"),
            raw=data,
        )


@dataclass
class Technicals(_DictAccessMixin):
    """Technical indicators (Pro plan)."""

    rsi_14: Optional[float] = None
    macd_line: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    fifty_day_average: Optional[float] = None
    technical_strength: Optional[float] = None
    price_direction: Optional[str] = None
    updated_at: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Technicals":
        return cls(
            rsi_14=data.get("rsi_14"),
            macd_line=data.get("macd_line"),
            macd_signal=data.get("macd_signal"),
            macd_histogram=data.get("macd_histogram"),
            fifty_day_average=data.get("fifty_day_average"),
            technical_strength=data.get("technical_strength"),
            price_direction=data.get("price_direction"),
            updated_at=data.get("updated_at"),
            raw=data,
        )


@dataclass
class Valuation(_DictAccessMixin):
    """Proprietary fair-price valuation (Pro plan)."""

    fair_price: Optional[float] = None
    fair_price_confidence: Optional[float] = None
    calculated_at: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Valuation":
        return cls(
            fair_price=data.get("fair_price"),
            fair_price_confidence=data.get("fair_price_confidence"),
            calculated_at=data.get("calculated_at"),
            raw=data,
        )


@dataclass
class Analysts(_DictAccessMixin):
    """Analyst consensus data (Pro plan)."""

    target_mean: Optional[float] = None
    target_median: Optional[float] = None
    target_high: Optional[float] = None
    target_low: Optional[float] = None
    consensus: Optional[str] = None
    consensus_score: Optional[float] = None
    num_analysts: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Analysts":
        return cls(
            target_mean=data.get("target_mean"),
            target_median=data.get("target_median"),
            target_high=data.get("target_high"),
            target_low=data.get("target_low"),
            consensus=data.get("consensus"),
            consensus_score=data.get("consensus_score"),
            num_analysts=data.get("num_analysts"),
            raw=data,
        )


@dataclass
class RelatedSymbol(_DictAccessMixin):
    """Another symbol of the same company, from GET /company/{symbol}/.

    ``relationship`` is ``"TRANSFERRED_FROM"`` / ``"TRANSFERRED_TO"`` for a
    market transfer (the same company under a new symbol, for example from
    Nomu to the Main Market) or ``"MERGED_INTO"`` / ``"MERGED_FROM"`` for a
    merger.
    """

    symbol: Optional[str] = None
    market: Optional[str] = None
    relationship: Optional[str] = None
    effective_date: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RelatedSymbol":
        return cls(
            symbol=data.get("symbol"),
            market=data.get("market"),
            relationship=data.get("relationship"),
            effective_date=data.get("effective_date"),
            raw=data,
        )


@dataclass
class Company(_DictAccessMixin):
    """Response from GET /company/{symbol}/. Fields vary by plan.

    The listing fields are on every plan: ``listing_status`` (``"listed"`` or
    ``"delisted"``), ``listing_date`` (first session on the exchange, through a
    market transfer), ``market_listing_date`` (first session on the current
    market), ``delisted_on`` (last session listed), ``inactive_reason``
    (``"transferred"``, ``"merged"`` or ``"delisted"``) and
    ``related_symbols``. A date the data does not hold is ``None``.

    ``sector`` is the English sector name, the same as ``sector_name``. The API
    sends no industry, so ``industry`` is ``None``.
    """

    symbol: Optional[str] = None
    name: Optional[str] = None
    name_en: Optional[str] = None
    current_price: Optional[float] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    description: Optional[str] = None
    website: Optional[str] = None
    country: Optional[str] = None
    currency: Optional[str] = None
    fundamentals: Optional[Fundamentals] = None
    technicals: Optional[Technicals] = None
    valuation: Optional[Valuation] = None
    analysts: Optional[Analysts] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)
    listing_status: Optional[str] = None
    listing_date: Optional[str] = None
    market_listing_date: Optional[str] = None
    delisted_on: Optional[str] = None
    inactive_reason: Optional[str] = None
    related_symbols: List[RelatedSymbol] = field(default_factory=list)
    sector_name: Optional[str] = None
    sector_name_ar: Optional[str] = None
    market_id: Optional[str] = None
    security_type: Optional[str] = None
    isin: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Company":
        def _sub(key, klass):
            v = data.get(key)
            return klass.from_dict(v) if isinstance(v, dict) else None

        return cls(
            symbol=data.get("symbol"),
            name=data.get("name"),
            name_en=data.get("name_en"),
            current_price=data.get("current_price"),
            sector=data.get("sector") or data.get("sector_name"),
            industry=data.get("industry"),
            sector_name=data.get("sector_name"),
            sector_name_ar=data.get("sector_name_ar"),
            market_id=data.get("market_id"),
            security_type=data.get("security_type"),
            isin=data.get("isin"),
            description=data.get("description"),
            website=data.get("website"),
            country=data.get("country"),
            currency=data.get("currency"),
            fundamentals=_sub("fundamentals", Fundamentals),
            technicals=_sub("technicals", Technicals),
            valuation=_sub("valuation", Valuation),
            analysts=_sub("analysts", Analysts),
            raw=data,
            listing_status=data.get("listing_status"),
            listing_date=data.get("listing_date"),
            market_listing_date=data.get("market_listing_date"),
            delisted_on=data.get("delisted_on"),
            inactive_reason=data.get("inactive_reason"),
            related_symbols=[
                RelatedSymbol.from_dict(item) for item in (data.get("related_symbols") or []) if isinstance(item, dict)
            ],
        )


# ---------------------------------------------------------------------------
# Financials
# ---------------------------------------------------------------------------


@dataclass
class IncomeStatement(_DictAccessMixin):
    """A single income statement period.

    Which lines are filled depends on the company's ``statement_template``
    (see ``FinancialsResponse``): general companies have ``cost_of_revenue``,
    ``ebitda`` and the like; banks have ``net_interest_income`` and the other
    bank lines. A line is ``None`` when it is not reported or does not apply.
    Costs and expenses are positive amounts. Amounts are in SAR.
    """

    report_date: Optional[str] = None
    total_revenue: Optional[float] = None
    gross_profit: Optional[float] = None
    operating_income: Optional[float] = None
    net_income: Optional[float] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)
    statement_period: Optional[str] = None
    fiscal_year: Optional[int] = None
    fiscal_quarter: Optional[int] = None
    cost_of_revenue: Optional[float] = None
    selling_general_admin_expenses: Optional[float] = None
    depreciation_and_amortization: Optional[float] = None
    ebitda: Optional[float] = None
    finance_costs: Optional[float] = None
    income_before_zakat_and_tax: Optional[float] = None
    zakat_and_income_tax: Optional[float] = None
    basic_eps: Optional[float] = None
    interest_income: Optional[float] = None
    interest_expense: Optional[float] = None
    net_interest_income: Optional[float] = None
    net_fee_and_commission_income: Optional[float] = None
    non_interest_income: Optional[float] = None
    operating_expenses: Optional[float] = None
    credit_loss_provisions: Optional[float] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "IncomeStatement":
        names = [f.name for f in dataclass_fields(cls) if f.name != "raw"]
        return cls(raw=data, **{name: data.get(name) for name in names})


@dataclass
class BalanceSheet(_DictAccessMixin):
    """A single balance sheet period.

    Lines depend on the company's ``statement_template``. General companies
    have current and non-current subtotals; banks have deposits, loans and
    investments. ``stockholders_equity`` is the parent shareholders' equity;
    ``total_equity`` adds non-controlling interests.
    Amounts are in SAR.
    """

    report_date: Optional[str] = None
    total_assets: Optional[float] = None
    total_liabilities: Optional[float] = None
    stockholders_equity: Optional[float] = None
    total_debt: Optional[float] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)
    statement_period: Optional[str] = None
    fiscal_year: Optional[int] = None
    fiscal_quarter: Optional[int] = None
    cash_and_cash_equivalents: Optional[float] = None
    trade_receivables: Optional[float] = None
    inventories: Optional[float] = None
    total_current_assets: Optional[float] = None
    property_plant_and_equipment: Optional[float] = None
    intangible_assets: Optional[float] = None
    total_non_current_assets: Optional[float] = None
    trade_payables: Optional[float] = None
    total_current_liabilities: Optional[float] = None
    long_term_debt: Optional[float] = None
    lease_liabilities: Optional[float] = None
    end_of_service_benefits: Optional[float] = None
    total_non_current_liabilities: Optional[float] = None
    share_capital: Optional[float] = None
    retained_earnings: Optional[float] = None
    total_equity: Optional[float] = None
    cash_and_central_bank_balances: Optional[float] = None
    due_from_banks: Optional[float] = None
    investments: Optional[float] = None
    loans_and_financing_net: Optional[float] = None
    due_to_banks: Optional[float] = None
    customer_deposits: Optional[float] = None
    demand_deposits: Optional[float] = None
    time_deposits: Optional[float] = None
    statutory_reserve: Optional[float] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BalanceSheet":
        names = [f.name for f in dataclass_fields(cls) if f.name != "raw"]
        return cls(raw=data, **{name: data.get(name) for name in names})


@dataclass
class CashFlow(_DictAccessMixin):
    """A single cash flow period.

    Lines are signed: an outflow such as ``capital_expenditures`` or
    ``dividends_paid`` is negative. ``cash_at_end_of_period`` is a balance.
    Amounts are in SAR.
    """

    report_date: Optional[str] = None
    operating_cash_flow: Optional[float] = None
    investing_cash_flow: Optional[float] = None
    financing_cash_flow: Optional[float] = None
    free_cash_flow: Optional[float] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)
    statement_period: Optional[str] = None
    fiscal_year: Optional[int] = None
    fiscal_quarter: Optional[int] = None
    change_in_working_capital: Optional[float] = None
    zakat_and_tax_paid: Optional[float] = None
    capital_expenditures: Optional[float] = None
    dividends_paid: Optional[float] = None
    net_change_in_cash: Optional[float] = None
    cash_at_end_of_period: Optional[float] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CashFlow":
        names = [f.name for f in dataclass_fields(cls) if f.name != "raw"]
        return cls(raw=data, **{name: data.get(name) for name in names})


@dataclass
class FinancialsResponse(_DictAccessMixin):
    """Response from GET /financials/{symbol}/.

    ``statement_template`` is ``"general"``, ``"bank"`` or ``"insurance"`` and
    decides which lines each statement row carries. ``currency`` is always
    ``"SAR"``; ``reporting_currency`` is the currency the company files in.
    """

    symbol: Optional[str] = None
    income_statements: List[IncomeStatement] = field(default_factory=list)
    balance_sheets: List[BalanceSheet] = field(default_factory=list)
    cash_flows: List[CashFlow] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)
    statement_period: Optional[str] = None
    statement_template: Optional[str] = None
    currency: Optional[str] = None
    reporting_currency: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FinancialsResponse":
        return cls(
            symbol=data.get("symbol"),
            statement_period=data.get("statement_period"),
            statement_template=data.get("statement_template"),
            currency=data.get("currency"),
            reporting_currency=data.get("reporting_currency"),
            income_statements=[IncomeStatement.from_dict(i) for i in data.get("income_statements", [])],
            balance_sheets=[BalanceSheet.from_dict(b) for b in data.get("balance_sheets", [])],
            cash_flows=[CashFlow.from_dict(c) for c in data.get("cash_flows", [])],
            raw=data,
        )


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------


@dataclass
class RatioRow(_DictAccessMixin):
    """A single analytics ratios row."""

    report_date: Optional[str] = None
    statement_period: Optional[str] = None
    fiscal_year: Optional[int] = None
    fiscal_quarter: Optional[int] = None
    ratios: Dict[str, Any] = field(default_factory=dict)
    key_metrics: Dict[str, Any] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RatioRow":
        return cls(
            report_date=data.get("report_date"),
            statement_period=data.get("statement_period"),
            fiscal_year=data.get("fiscal_year"),
            fiscal_quarter=data.get("fiscal_quarter"),
            ratios=_dict_or_empty(data.get("ratios")),
            key_metrics=_dict_or_empty(data.get("key_metrics")),
            raw=data,
        )


@dataclass
class RatiosResponse(_DictAccessMixin):
    """Response from GET /ratios/{symbol}/."""

    symbol: Optional[str] = None
    rows: List[RatioRow] = field(default_factory=list)
    meta: Any = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RatiosResponse":
        rows_data = data.get("rows")
        if rows_data is None:
            rows_data = data.get("ratios", [])
        if not isinstance(rows_data, list):
            rows_data = data.get("ratios", [])
        if not isinstance(rows_data, list):
            rows_data = []
        return cls(
            symbol=data.get("symbol"),
            rows=[RatioRow.from_dict(row) for row in rows_data if isinstance(row, dict)],
            meta=data.get("meta"),
            raw=data,
        )


@dataclass
class CompareRow(_DictAccessMixin):
    """A single company row from compare analytics.

    ``sector`` is the English sector name, the same as ``sector_name``.
    """

    symbol: Optional[str] = None
    company_name: Optional[str] = None
    sector: Optional[str] = None
    market_cap: Optional[float] = None
    current_price: Optional[float] = None
    coverage: Any = None
    ratios: Dict[str, Any] = field(default_factory=dict)
    key_metrics: Dict[str, Any] = field(default_factory=dict)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)
    sector_name: Optional[str] = None
    sector_name_ar: Optional[str] = None
    market_id: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CompareRow":
        return cls(
            symbol=data.get("symbol"),
            company_name=data.get("company_name"),
            sector=data.get("sector") or data.get("sector_name"),
            sector_name=data.get("sector_name"),
            sector_name_ar=data.get("sector_name_ar"),
            market_id=data.get("market_id"),
            market_cap=data.get("market_cap"),
            current_price=data.get("current_price"),
            coverage=data.get("coverage"),
            ratios=_dict_or_empty(data.get("ratios")),
            key_metrics=_dict_or_empty(data.get("key_metrics")),
            raw=data,
        )


@dataclass
class CompareResponse(_DictAccessMixin):
    """Response from GET /compare/."""

    rows: List[CompareRow] = field(default_factory=list)
    meta: Any = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CompareResponse":
        rows_data = data.get("rows")
        if rows_data is None:
            rows_data = data.get("results", [])
        if not isinstance(rows_data, list):
            rows_data = data.get("results", [])
        if not isinstance(rows_data, list):
            rows_data = []
        return cls(
            rows=[CompareRow.from_dict(row) for row in rows_data if isinstance(row, dict)],
            meta=data.get("meta"),
            raw=data,
        )


# ---------------------------------------------------------------------------
# Dividends
# ---------------------------------------------------------------------------


@dataclass
class DividendPayment(_DictAccessMixin):
    """A single dividend payment record."""

    value: Optional[float] = None
    value_percent: Optional[float] = None
    period: Optional[str] = None
    fiscal_year: Optional[int] = None
    announcement_date: Optional[str] = None
    eligibility_date: Optional[str] = None
    distribution_date: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DividendPayment":
        return cls(
            value=data.get("value"),
            value_percent=data.get("value_percent"),
            period=data.get("period"),
            fiscal_year=data.get("fiscal_year"),
            announcement_date=data.get("announcement_date"),
            eligibility_date=data.get("eligibility_date"),
            distribution_date=data.get("distribution_date"),
            raw=data,
        )


@dataclass
class DividendsResponse(_DictAccessMixin):
    """Response from GET /dividends/{symbol}/."""

    symbol: Optional[str] = None
    current_price: Optional[float] = None
    trailing_12m_yield: Optional[float] = None
    trailing_12m_dividends: Optional[float] = None
    payments_last_year: Optional[int] = None
    upcoming: List[DividendPayment] = field(default_factory=list)
    history: List[DividendPayment] = field(default_factory=list)
    total: Optional[int] = None
    limit: Optional[int] = None
    offset: Optional[int] = None
    has_more: Optional[bool] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DividendsResponse":
        return cls(
            symbol=data.get("symbol"),
            current_price=data.get("current_price"),
            trailing_12m_yield=data.get("trailing_12m_yield"),
            trailing_12m_dividends=data.get("trailing_12m_dividends"),
            payments_last_year=data.get("payments_last_year"),
            upcoming=[DividendPayment.from_dict(u) for u in data.get("upcoming", [])],
            history=[DividendPayment.from_dict(h) for h in data.get("history", [])],
            total=data.get("total"),
            limit=data.get("limit"),
            offset=data.get("offset"),
            has_more=data.get("has_more"),
            raw=data,
        )


# ---------------------------------------------------------------------------
# Corporate actions
# ---------------------------------------------------------------------------


@dataclass
class CorporateAction(_DictAccessMixin):
    """A completed bonus issue or share split."""

    id: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    announcement_date: Optional[str] = None
    eligibility_date: Optional[str] = None
    # First session with adjusted prices.
    adjustment_date: Optional[str] = None
    register_date: Optional[str] = None
    distribution_date: Optional[str] = None
    shares_before: Optional[int] = None
    shares_after: Optional[int] = None
    # Bonus issues only. None when the grant is not a whole-number ratio.
    bonus_shares: Optional[int] = None
    for_each_existing_shares: Optional[int] = None
    # Share splits only.
    par_before: Optional[float] = None
    par_after: Optional[float] = None
    new_shares_for_each_existing: Optional[int] = None
    terms: Optional[Dict[str, Any]] = None
    securities: List[Dict[str, Any]] = field(default_factory=list)
    components: List[Dict[str, Any]] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CorporateAction":
        return cls(
            id=data.get("id"),
            type=data.get("type"),
            status=data.get("status"),
            announcement_date=data.get("announcement_date"),
            eligibility_date=data.get("eligibility_date"),
            adjustment_date=data.get("adjustment_date"),
            register_date=data.get("register_date"),
            distribution_date=data.get("distribution_date"),
            shares_before=data.get("shares_before"),
            shares_after=data.get("shares_after"),
            bonus_shares=data.get("bonus_shares"),
            for_each_existing_shares=data.get("for_each_existing_shares"),
            par_before=data.get("par_before"),
            par_after=data.get("par_after"),
            new_shares_for_each_existing=data.get("new_shares_for_each_existing"),
            terms=data.get("terms"),
            securities=data.get("securities") or [],
            components=data.get("components") or [],
            raw=data,
        )


@dataclass
class CorporateActionsResponse(_DictAccessMixin):
    """Response from GET /corporate-actions/."""

    symbol: Optional[str] = None
    market: Optional[str] = None
    actions: List[CorporateAction] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CorporateActionsResponse":
        return cls(
            symbol=data.get("symbol"),
            market=data.get("market"),
            actions=[CorporateAction.from_dict(a) for a in data.get("actions") or []],
            raw=data,
        )


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


@dataclass
class Event(_DictAccessMixin):
    """A single stock event from GET /events/."""

    symbol: Optional[str] = None
    stock_name: Optional[str] = None
    event_type: Optional[str] = None
    importance: Optional[str] = None
    sentiment: Optional[str] = None
    description: Optional[str] = None
    article_date: Optional[str] = None
    created_at: Optional[str] = None
    # Official announcement the event was built from:
    # {"name": "Saudi Exchange" | "Capital Market Authority", "url": ...}.
    # None when the event has no official announcement.
    source: Optional[Dict[str, Any]] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)
    event_date: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Event":
        return cls(
            symbol=data.get("symbol"),
            stock_name=data.get("stock_name"),
            event_type=data.get("event_type"),
            importance=data.get("importance"),
            sentiment=data.get("sentiment"),
            description=data.get("description"),
            article_date=data.get("article_date"),
            created_at=data.get("created_at"),
            source=data.get("source"),
            event_date=data.get("event_date"),
            raw=data,
        )


@dataclass
class EventsResponse(_DictAccessMixin):
    """Response from GET /events/."""

    events: List[Event] = field(default_factory=list)
    count: Optional[int] = None
    available_types: List[str] = field(default_factory=list)
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "EventsResponse":
        return cls(
            events=[Event.from_dict(e) for e in data.get("events", [])],
            count=data.get("count"),
            available_types=data.get("available_types", []),
            raw=data,
        )


# ---------------------------------------------------------------------------
# Market Depth
# ---------------------------------------------------------------------------


@dataclass
class DepthLevel(_DictAccessMixin):
    """A single bid/ask level from market depth."""

    level: Optional[int] = None
    price: Optional[float] = None
    quantity: Optional[int] = None
    order_count: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DepthLevel":
        return cls(
            level=data.get("level"),
            price=data.get("price"),
            quantity=data.get("quantity"),
            order_count=data.get("order_count"),
            raw=data,
        )


@dataclass
class MarketDepth(_DictAccessMixin):
    """Response from GET /market/depth/{symbol}/ (and depth WS snapshots)."""

    symbol: Optional[str] = None
    updated_at: Optional[str] = None
    session: Optional[str] = None
    book_state: Optional[str] = None
    levels: Optional[int] = None
    best_bid: Optional[float] = None
    best_ask: Optional[float] = None
    spread: Optional[float] = None
    spread_bps: Optional[float] = None
    total_bid_quantity_top5: Optional[int] = None
    total_ask_quantity_top5: Optional[int] = None
    level_imbalance: Optional[float] = None
    bids: List[DepthLevel] = field(default_factory=list)
    asks: List[DepthLevel] = field(default_factory=list)
    entitled_levels: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MarketDepth":
        return cls(
            symbol=data.get("symbol"),
            updated_at=data.get("updated_at"),
            session=data.get("session"),
            book_state=data.get("book_state"),
            levels=data.get("levels"),
            best_bid=data.get("best_bid"),
            best_ask=data.get("best_ask"),
            spread=data.get("spread"),
            spread_bps=data.get("spread_bps"),
            total_bid_quantity_top5=data.get("total_bid_quantity_top5"),
            total_ask_quantity_top5=data.get("total_ask_quantity_top5"),
            level_imbalance=data.get("level_imbalance"),
            bids=[DepthLevel.from_dict(b) for b in data.get("bids", []) or []],
            asks=[DepthLevel.from_dict(a) for a in data.get("asks", []) or []],
            entitled_levels=data.get("entitled_levels"),
            raw=data,
        )


# ---------------------------------------------------------------------------
# Live Trades
# ---------------------------------------------------------------------------

TradeSide = Literal["buy", "sell"]


def _normalize_trade_side(value: Any) -> Optional[TradeSide]:
    """Normalize optional trade side while preserving backward compatibility."""
    if value is None:
        return None
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized == "buy":
            return "buy"
        if normalized == "sell":
            return "sell"
    return None


@dataclass
class TradeEvent(_DictAccessMixin):
    """A single trade print from GET /market/trades/{symbol}/ or WS trade."""

    event_time: Optional[str] = None
    price: Optional[float] = None
    quantity: Optional[int] = None
    value: Optional[float] = None
    side: Optional[TradeSide] = None
    market_session: Optional[str] = None
    symbol: Optional[str] = None
    timestamp: Optional[str] = None
    # Upstream exchange sequence. With the symbol and the Asia/Riyadh day of
    # event_time it identifies a print; the number can repeat on a later day.
    trade_seq: Optional[int] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TradeEvent":
        return cls(
            trade_seq=data.get("trade_seq"),
            event_time=data.get("event_time"),
            price=data.get("price"),
            quantity=data.get("quantity"),
            value=data.get("value"),
            side=_normalize_trade_side(data.get("side")),
            market_session=data.get("market_session"),
            symbol=data.get("symbol"),
            timestamp=data.get("timestamp"),
            raw=data,
        )


@dataclass
class TradesSummary(_DictAccessMixin):
    """Aggregate summary for a trades response."""

    event_count: Optional[int] = None
    trade_quantity: Optional[int] = None
    trade_value: Optional[float] = None
    latest_event_time: Optional[str] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TradesSummary":
        return cls(
            event_count=data.get("event_count"),
            trade_quantity=data.get("trade_quantity"),
            trade_value=data.get("trade_value"),
            latest_event_time=data.get("latest_event_time"),
            raw=data,
        )


@dataclass
class TradesPage(_DictAccessMixin):
    """Paging block on dated GET /market/trades/{symbol}/?date=... calls."""

    limit: Optional[int] = None
    has_more: Optional[bool] = None
    next_cursor: Optional[str] = None
    last_trade_seq: Optional[int] = None
    order: Optional[str] = None
    recovery: Optional[str] = None
    complete_official_volume: Optional[bool] = None
    scan_capped: Optional[bool] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TradesPage":
        return cls(
            limit=data.get("limit"),
            has_more=data.get("has_more"),
            next_cursor=data.get("next_cursor"),
            last_trade_seq=data.get("last_trade_seq"),
            order=data.get("order"),
            recovery=data.get("recovery"),
            complete_official_volume=data.get("complete_official_volume"),
            scan_capped=data.get("scan_capped"),
            raw=data,
        )


@dataclass
class TradesResponse(_DictAccessMixin):
    """Response from GET /market/trades/{symbol}/ (and trades WS snapshots)."""

    symbol: Optional[str] = None
    updated_at: Optional[str] = None
    count: Optional[int] = None
    events: List[TradeEvent] = field(default_factory=list)
    summary: Optional[TradesSummary] = None
    # Present only on dated (recovery) calls.
    page: Optional[TradesPage] = None
    raw: Dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TradesResponse":
        summary_data = data.get("summary")
        page_data = data.get("page")
        return cls(
            symbol=data.get("symbol"),
            updated_at=data.get("updated_at"),
            count=data.get("count"),
            events=[TradeEvent.from_dict(e) for e in data.get("events", []) or []],
            summary=(TradesSummary.from_dict(summary_data) if isinstance(summary_data, dict) else None),
            page=TradesPage.from_dict(page_data) if isinstance(page_data, dict) else None,
            raw=data,
        )
