"""Tests for typed response models."""

import pytest
import responses
from sahmk import SahmkClient
from sahmk.models import (
    Quote,
    Liquidity,
    BatchQuote,
    BatchQuotesResponse,
    HistoricalResponse,
    HistoricalMetadata,
    OHLCV,
    MarketSummary,
    MarketMover,
    MarketMoversResponse,
    Sector,
    SectorsResponse,
    Company,
    Fundamentals,
    Technicals,
    Valuation,
    Analysts,
    FinancialsResponse,
    IncomeStatement,
    BalanceSheet,
    CashFlow,
    RatioRow,
    RatiosResponse,
    CompareRow,
    CompareResponse,
    DividendsResponse,
    DividendPayment,
    Event,
    EventsResponse,
    DepthLevel,
    MarketDepth,
    TradeEvent,
    TradesSummary,
    TradesResponse,
)


@pytest.fixture
def client():
    return SahmkClient(
        api_key="shmk_test_models",
        base_url="https://mock-api.sahmk.sa/api/v1",
        retries=0,
    )


QUOTE_DATA = {
    "symbol": "2222",
    "name": "أرامكو السعودية",
    "name_en": "Saudi Arabian Oil Co",
    "price": 25.86,
    "change": 0.18,
    "change_percent": 0.7,
    "open": 25.6,
    "high": 25.86,
    "low": 25.6,
    "previous_close": 25.68,
    "volume": 9803705,
    "value": 252308343.0,
    "bid": 25.82,
    "ask": 25.86,
    "liquidity": {
        "inflow_value": 184950463.03,
        "inflow_volume": 7182468,
        "inflow_trades": 7261,
        "outflow_value": 67357881.91,
        "outflow_volume": 2621237,
        "outflow_trades": 5028,
        "net_value": 117592581.12,
    },
    "updated_at": "2026-02-10T12:19:22+00:00",
    "is_delayed": False,
}


class TestQuoteModel:
    def test_from_dict(self):
        q = Quote.from_dict(QUOTE_DATA)
        assert q.symbol == "2222"
        assert q.price == 25.86
        assert q.name_en == "Saudi Arabian Oil Co"
        assert q.volume == 9803705
        assert q.is_delayed is False

    def test_liquidity_nested(self):
        q = Quote.from_dict(QUOTE_DATA)
        assert q.liquidity is not None
        assert q.liquidity.net_value == 117592581.12
        assert q.liquidity.inflow_trades == 7261

    def test_dict_access_backwards_compat(self):
        q = Quote.from_dict(QUOTE_DATA)
        assert q["symbol"] == "2222"
        assert q["price"] == 25.86
        assert "volume" in q
        assert q.get("nonexistent", "default") == "default"

    def test_raw_attribute(self):
        q = Quote.from_dict(QUOTE_DATA)
        assert q.raw == QUOTE_DATA
        assert q.raw is QUOTE_DATA

    @responses.activate
    def test_client_returns_quote(self, client):
        responses.add(
            responses.GET,
            f"{client.base_url}/quote/2222/",
            json=QUOTE_DATA,
            status=200,
        )
        result = client.quote("2222")
        assert isinstance(result, Quote)
        assert result.symbol == "2222"
        assert result["price"] == 25.86


class TestBatchQuotesModel:
    def test_from_dict(self):
        data = {
            "quotes": [
                {"symbol": "2222", "price": 25.86, "net_liquidity": 117592581.12},
                {"symbol": "1120", "price": 88.20},
            ],
            "count": 2,
        }
        resp = BatchQuotesResponse.from_dict(data)
        assert resp.count == 2
        assert len(resp.quotes) == 2
        assert isinstance(resp.quotes[0], BatchQuote)
        assert resp.quotes[0].symbol == "2222"
        assert resp.quotes[0].net_liquidity == 117592581.12

    def test_dict_access(self):
        data = {"quotes": [{"symbol": "2222"}], "count": 1}
        resp = BatchQuotesResponse.from_dict(data)
        assert resp["count"] == 1
        assert resp["quotes"][0]["symbol"] == "2222"

    def test_from_dict_resolution_block_maps_ambiguous_and_unknown(self):
        data = {
            "quotes": [{"symbol": "2222", "requested_identifier": "أرامكو"}],
            "count": 1,
            "resolution": {
                "requested_count": 3,
                "resolved_count": 1,
                "ambiguous": [{"input": "البنك", "candidates": [{"symbol": "1120"}]}],
                "not_found": [{"input": "NOT_A_STOCK"}],
            },
        }
        resp = BatchQuotesResponse.from_dict(data)
        assert len(resp.ambiguous) == 1
        assert resp.ambiguous[0]["input"] == "البنك"
        assert len(resp.unknown) == 1
        assert resp.unknown[0]["input"] == "NOT_A_STOCK"

    @responses.activate
    def test_client_returns_batch(self, client):
        data = {"quotes": [{"symbol": "2222", "price": 25.86}], "count": 1}
        responses.add(
            responses.GET,
            f"{client.base_url}/quotes/",
            json=data,
            status=200,
        )
        result = client.quotes(["2222"])
        assert isinstance(result, BatchQuotesResponse)
        assert result.count == 1


class TestHistoricalModel:
    def test_from_dict(self):
        data = {
            "symbol": "2222",
            "interval": "1d",
            "from": "2026-01-01",
            "to": "2026-01-28",
            "count": 1,
            "data": [
                {
                    "date": "2026-01-28",
                    "open": 25.3,
                    "high": 25.68,
                    "low": 25.3,
                    "close": 25.64,
                    "volume": 15738067,
                    "adjusted_close": 25.64,
                    "turnover": 402108076.72,
                },
            ],
        }
        resp = HistoricalResponse.from_dict(data)
        assert resp.symbol == "2222"
        assert resp.interval == "1d"
        assert resp.from_date == "2026-01-01"
        assert resp.to_date == "2026-01-28"
        assert len(resp.data) == 1
        assert isinstance(resp.data[0], OHLCV)
        assert resp.data[0].close == 25.64
        assert resp.data[0].turnover == 402108076.72

    def test_dict_access(self):
        data = {"symbol": "2222", "interval": "1d", "data": [], "from": "2026-01-01"}
        resp = HistoricalResponse.from_dict(data)
        assert resp["symbol"] == "2222"
        assert resp["from"] == "2026-01-01"

    def test_from_dict_with_metadata_and_intraday_fields(self):
        data = {
            "symbol": "2222",
            "interval": "30m",
            "from": "2026-01-01",
            "to": "2026-01-03",
            "count": 2,
            "metadata": {
                "interval": "30m",
                "source": "real-time",
                "is_intraday": True,
                "is_final": False,
                "partial": True,
                "latest_bar_at": "2026-01-03T12:30:00+03:00",
            },
            "data": [
                {
                    "date": "2026-01-03T12:00:00+03:00",
                    "open": 31.8,
                    "high": 32.0,
                    "low": 31.7,
                    "close": 31.95,
                    "volume": 8300,
                    "number_of_trades": 140,
                    "is_final": True,
                    "partial": False,
                }
            ],
        }
        resp = HistoricalResponse.from_dict(data)
        assert resp.interval == "30m"
        assert isinstance(resp.metadata, HistoricalMetadata)
        assert resp.metadata is not None
        assert resp.metadata.source == "real-time"
        assert resp.metadata.is_intraday is True
        assert resp.data[0].number_of_trades == 140
        assert resp.data[0].is_final is True
        assert resp.data[0].partial is False

    def test_from_dict_without_metadata_stays_compatible(self):
        data = {
            "symbol": "2222",
            "interval": "1d",
            "from": "2026-01-01",
            "to": "2026-01-28",
            "count": 1,
            "data": [
                {"date": "2026-01-28", "open": 25.3, "high": 25.68, "low": 25.3, "close": 25.64, "volume": 15738067}
            ],
        }
        resp = HistoricalResponse.from_dict(data)
        assert resp.metadata is None
        assert resp.data[0].number_of_trades is None
        assert resp.data[0].is_final is None
        assert resp.data[0].partial is None

    def test_from_dict_top_level_intraday_metadata_is_mapped(self):
        data = {
            "symbol": "2222",
            "interval": "60m",
            "source": "developer_intraday_bar",
            "is_intraday": True,
            "is_final": False,
            "partial": True,
            "latest_bar_at": "2026-01-03T14:00:00+03:00",
            "from": "2026-01-01",
            "to": "2026-01-03",
            "count": 0,
            "data": [],
        }
        resp = HistoricalResponse.from_dict(data)
        assert resp.metadata is not None
        assert resp.metadata.source == "developer_intraday_bar"
        assert resp.metadata.is_intraday is True
        assert resp.metadata.partial is True


class TestMarketModels:
    def test_market_summary(self):
        data = {
            "index": "TASI",
            "is_delayed": True,
            "index_value": 11458.11,
            "index_change": 76.28,
            "index_change_percent": 0.67,
            "total_volume": 279874553,
            "advancing": 117,
            "declining": 139,
            "market_mood": "bullish",
        }
        ms = MarketSummary.from_dict(data)
        assert ms.index == "TASI"
        assert ms.is_delayed is True
        assert ms.index_value == 11458.11
        assert ms.market_mood == "bullish"
        assert ms["advancing"] == 117

    def test_market_depth(self):
        data = {
            "symbol": "2222",
            "updated_at": "2026-07-23T12:19:57.945165+00:00",
            "session": "regular",
            "book_state": "normal",
            "levels": 2,
            "best_bid": 26.8,
            "best_ask": 26.84,
            "spread": 0.04,
            "spread_bps": 14.93,
            "total_bid_quantity_top5": 36,
            "total_ask_quantity_top5": 72849,
            "level_imbalance": -0.895,
            "bids": [{"level": 0, "price": 26.8, "quantity": 16, "order_count": 2}],
            "asks": [{"level": 0, "price": 26.84, "quantity": 65031, "order_count": 50}],
            "entitled_levels": 5,
        }
        depth = MarketDepth.from_dict(data)
        assert depth.symbol == "2222"
        assert depth.best_bid == 26.8
        assert depth.spread == 0.04
        assert isinstance(depth.bids[0], DepthLevel)
        assert depth.bids[0].price == 26.8
        assert depth.asks[0].order_count == 50
        assert depth["book_state"] == "normal"
        assert depth.entitled_levels == 5

    def test_trades_response(self):
        data = {
            "symbol": "2222",
            "updated_at": "2026-07-29T11:21:23+00:00",
            "count": 1,
            "events": [
                {
                    "event_time": "2026-07-29T11:21:23+00:00",
                    "price": 26.18,
                    "quantity": 750,
                    "value": 19635.0,
                    "side": "buy",
                }
            ],
            "summary": {
                "event_count": 1,
                "trade_quantity": 750,
                "trade_value": 19635.0,
                "latest_event_time": "2026-07-29T11:21:23+00:00",
            },
        }
        resp = TradesResponse.from_dict(data)
        assert resp.symbol == "2222"
        assert isinstance(resp.events[0], TradeEvent)
        assert resp.events[0].price == 26.18
        assert resp.events[0].side == "buy"
        assert isinstance(resp.summary, TradesSummary)
        assert resp.summary.trade_value == 19635.0
        assert resp["count"] == 1

    def test_trades_response_side_nullable_or_missing(self):
        data = {
            "symbol": "2222",
            "updated_at": "2026-07-29T11:21:23+00:00",
            "count": 3,
            "events": [
                {
                    "event_time": "2026-07-29T11:21:23+00:00",
                    "price": 26.18,
                    "quantity": 1,
                    "value": 26.18,
                    "side": "buy",
                },
                {
                    "event_time": "2026-07-29T11:21:22+00:00",
                    "price": 26.17,
                    "quantity": 1,
                    "value": 26.17,
                    "side": "sell",
                },
                {"event_time": "2026-07-29T11:21:21+00:00", "price": 26.16, "quantity": 1, "value": 26.16},
            ],
        }
        resp = TradesResponse.from_dict(data)
        assert [event.side for event in resp.events] == ["buy", "sell", None]

        nullable = TradeEvent.from_dict(
            {
                "event_time": "2026-07-29T11:21:20+00:00",
                "price": 26.15,
                "quantity": 1,
                "value": 26.15,
                "side": None,
            }
        )
        assert nullable.side is None

    def test_trades_response_side_invalid_is_safely_ignored(self):
        event = TradeEvent.from_dict(
            {
                "event_time": "2026-07-29T11:21:20+00:00",
                "price": 26.15,
                "quantity": 1,
                "value": 26.15,
                "side": "unknown",
            }
        )
        assert event.side is None

    def test_market_movers_from_gainers(self):
        data = {
            "index": "NOMU",
            "is_delayed": True,
            "gainers": [{"symbol": "4194", "price": 59.5, "change_percent": 8.97}],
            "count": 1,
        }
        resp = MarketMoversResponse.from_dict(data, list_key="gainers")
        assert resp.count == 1
        assert resp.index == "NOMU"
        assert resp.is_delayed is True
        assert len(resp.stocks) == 1
        assert resp.stocks[0].change_percent == 8.97

    def test_market_movers_from_losers(self):
        data = {
            "index": "TASI",
            "is_delayed": False,
            "losers": [{"symbol": "9639", "change_percent": -8.89}],
            "count": 1,
        }
        resp = MarketMoversResponse.from_dict(data, list_key="losers")
        assert resp.index == "TASI"
        assert resp.is_delayed is False
        assert resp.stocks[0].change_percent == -8.89

    def test_sectors(self):
        data = {
            "index": "TASI",
            "is_delayed": True,
            "sectors": [
                {"id": "TBNI", "name": "Banks", "change_percent": 0.45, "num_stocks": 10},
            ],
            "count": 1,
        }
        resp = SectorsResponse.from_dict(data)
        assert resp.count == 1
        assert resp.index == "TASI"
        assert resp.is_delayed is True
        assert isinstance(resp.sectors[0], Sector)
        assert resp.sectors[0].id == "TBNI"
        assert resp.sectors[0].num_stocks == 10

    @responses.activate
    def test_client_gainers(self, client):
        data = {
            "index": "NOMU",
            "is_delayed": True,
            "gainers": [{"symbol": "4194", "change_percent": 8.97}],
            "count": 1,
        }
        responses.add(
            responses.GET,
            f"{client.base_url}/market/gainers/",
            json=data,
            status=200,
        )
        result = client.gainers(index="nomuc")
        assert isinstance(result, MarketMoversResponse)
        assert result.index == "NOMU"
        assert result.stocks[0].symbol == "4194"
        request = responses.calls[0].request
        assert "index=NOMU" in request.url

    @responses.activate
    def test_client_losers(self, client):
        data = {"losers": [{"symbol": "9639", "change_percent": -8.89}], "count": 1}
        responses.add(
            responses.GET,
            f"{client.base_url}/market/losers/",
            json=data,
            status=200,
        )
        result = client.losers()
        assert isinstance(result, MarketMoversResponse)

    @responses.activate
    def test_client_sectors(self, client):
        data = {"sectors": [{"id": "TBNI", "name": "Banks"}], "count": 1}
        responses.add(
            responses.GET,
            f"{client.base_url}/market/sectors/",
            json=data,
            status=200,
        )
        result = client.sectors()
        assert isinstance(result, SectorsResponse)


class TestCompanyModel:
    COMPANY_DATA = {
        "symbol": "2222",
        "name_en": "Saudi Arabian Oil Co",
        "current_price": 25.64,
        "sector": "Energy",
        "fundamentals": {
            "market_cap": 6258120000000,
            "pe_ratio": 16.77,
            "eps": 1.54,
            "beta": 0.104,
            "fifty_two_week_high": 27.85,
        },
        "technicals": {
            "rsi_14": 55.3,
            "price_direction": "bullish",
        },
        "valuation": {
            "fair_price": 28.50,
            "fair_price_confidence": 0.85,
        },
        "analysts": {
            "consensus": "buy",
            "num_analysts": 15,
            "target_mean": 29.5,
        },
    }

    def test_from_dict_full(self):
        c = Company.from_dict(self.COMPANY_DATA)
        assert c.symbol == "2222"
        assert c.sector == "Energy"
        assert c.fundamentals.pe_ratio == 16.77
        assert c.technicals.rsi_14 == 55.3
        assert c.valuation.fair_price == 28.50
        assert c.analysts.consensus == "buy"

    def test_from_dict_free_plan(self):
        data = {"symbol": "2222", "name_en": "Aramco", "sector": "Energy"}
        c = Company.from_dict(data)
        assert c.symbol == "2222"
        assert c.fundamentals is None
        assert c.technicals is None

    def test_dict_access(self):
        c = Company.from_dict(self.COMPANY_DATA)
        assert c["symbol"] == "2222"
        assert c["fundamentals"]["market_cap"] == 6258120000000

    @responses.activate
    def test_client_returns_company(self, client):
        responses.add(
            responses.GET,
            f"{client.base_url}/company/2222/",
            json=self.COMPANY_DATA,
            status=200,
        )
        result = client.company("2222")
        assert isinstance(result, Company)
        assert result.fundamentals.eps == 1.54


class TestFinancialsModel:
    FINANCIALS_DATA = {
        "symbol": "2222",
        "income_statements": [
            {"report_date": "2025-09-30", "total_revenue": 418116750000.0, "net_income": 105000000000.0},
        ],
        "balance_sheets": [
            {"report_date": "2025-09-30", "total_assets": 2516431000000.0},
        ],
        "cash_flows": [
            {"report_date": "2025-09-30", "free_cash_flow": 88500000000.0},
        ],
    }

    def test_from_dict(self):
        f = FinancialsResponse.from_dict(self.FINANCIALS_DATA)
        assert f.symbol == "2222"
        assert len(f.income_statements) == 1
        assert f.income_statements[0].total_revenue == 418116750000.0
        assert f.balance_sheets[0].total_assets == 2516431000000.0
        assert f.cash_flows[0].free_cash_flow == 88500000000.0

    @responses.activate
    def test_client_returns_financials(self, client):
        responses.add(
            responses.GET,
            f"{client.base_url}/financials/2222/",
            json=self.FINANCIALS_DATA,
            status=200,
        )
        result = client.financials("2222")
        assert isinstance(result, FinancialsResponse)


class TestFinancialsStatementLines:
    GENERAL = {
        "symbol": "2222",
        "statement_period": "annual",
        "statement_template": "general",
        "currency": "SAR",
        "reporting_currency": "SAR",
        "income_statements": [
            {
                "report_date": "2025-12-31",
                "statement_period": "annual",
                "fiscal_year": 2025,
                "quarters_reported": 4,
                "quarters_covered": 4,
                "is_full_year": True,
                "total_revenue": 1671204000000.0,
                "cost_of_revenue": 772211000000.0,
                "gross_profit": 898993000000.0,
                "selling_general_admin_expenses": 83496000000.0,
                "depreciation_and_amortization": 93091000000.0,
                "ebitda": 799913000000.0,
                "operating_income": 706822000000.0,
                "finance_costs": 11091000000.0,
                "income_before_zakat_and_tax": 702860000000.0,
                "zakat_and_income_tax": 352650000000.0,
                "net_income": 348042000000.0,
                "basic_eps": 1.44,
            }
        ],
        "balance_sheets": [
            {
                "report_date": "2025-12-31",
                "statement_period": "annual",
                "fiscal_year": 2025,
                "quarters_reported": 4,
                "quarters_covered": 4,
                "is_full_year": True,
                "cash_and_cash_equivalents": 243099000000.0,
                "trade_receivables": 259227000000.0,
                "inventories": 70542000000.0,
                "total_current_assets": 596277000000.0,
                "property_plant_and_equipment": 1590748000000.0,
                "intangible_assets": 164825000000.0,
                "total_non_current_assets": 1955687000000.0,
                "total_assets": 2551964000000.0,
                "trade_payables": 157708000000.0,
                "total_current_liabilities": 298349000000.0,
                "long_term_debt": 308466000000.0,
                "lease_liabilities": None,
                "end_of_service_benefits": 25951000000.0,
                "total_non_current_liabilities": 531871000000.0,
                "total_liabilities": 830220000000.0,
                "share_capital": 90000000000.0,
                "retained_earnings": 1376057000000.0,
                "stockholders_equity": 1721744000000.0,
                "total_equity": 1721744000000.0,
                "total_debt": 363617000000.0,
            }
        ],
        "cash_flows": [
            {
                "report_date": "2025-12-31",
                "statement_period": "annual",
                "fiscal_year": 2025,
                "quarters_reported": 4,
                "quarters_covered": 4,
                "is_full_year": True,
                "operating_cash_flow": 510798000000.0,
                "change_in_working_capital": -330936000000.0,
                "zakat_and_tax_paid": -342422000000.0,
                "capital_expenditures": None,
                "investing_cash_flow": -203902000000.0,
                "dividends_paid": -320447000000.0,
                "financing_cash_flow": -280439000000.0,
                "net_change_in_cash": 26457000000.0,
                "cash_at_end_of_period": 243099000000.0,
                "free_cash_flow": 320354000000.0,
            }
        ],
        "semantics": {"income": "annual_full_year", "cashflow": "annual_full_year", "balance": "year_end_snapshot"},
        "reporting": {"reporting_cadence": "quarterly", "quarterly_income_convention": "standalone"},
    }

    BANK = {
        "symbol": "1120",
        "statement_period": "annual",
        "statement_template": "bank",
        "currency": "SAR",
        "reporting_currency": "SAR",
        "income_statements": [
            {
                "report_date": "2025-12-31",
                "statement_period": "annual",
                "fiscal_year": 2025,
                "quarters_reported": 4,
                "quarters_covered": 4,
                "is_full_year": True,
                "total_revenue": None,
                "interest_income": 55849516000.0,
                "interest_expense": 26003845000.0,
                "net_interest_income": 29845671000.0,
                "net_fee_and_commission_income": 5869207000.0,
                "non_interest_income": 9248294000.0,
                "gross_profit": None,
                "operating_expenses": 9126988000.0,
                "credit_loss_provisions": 2320481000.0,
                "operating_income": 39093965000.0,
                "income_before_zakat_and_tax": 27646496000.0,
                "zakat_and_income_tax": 2821986000.0,
                "net_income": 24791754000.0,
                "basic_eps": 5.85,
            }
        ],
        "balance_sheets": [
            {
                "report_date": "2025-12-31",
                "statement_period": "annual",
                "fiscal_year": 2025,
                "quarters_reported": 4,
                "quarters_covered": 4,
                "is_full_year": True,
                "cash_and_central_bank_balances": 54004876000.0,
                "due_from_banks": 26940586000.0,
                "investments": 176371577000.0,
                "loans_and_financing_net": 752759851000.0,
                "total_assets": 1043268297000.0,
                "due_to_banks": 117283797000.0,
                "customer_deposits": 667287500000.0,
                "demand_deposits": 421380121000.0,
                "time_deposits": 234601072000.0,
                "total_liabilities": 900355952000.0,
                "share_capital": 40000000000.0,
                "statutory_reserve": 40000000000.0,
                "retained_earnings": 34272747000.0,
                "stockholders_equity": 142912345000.0,
                "total_equity": 142912345000.0,
                "total_debt": None,
            }
        ],
        "cash_flows": [
            {
                "report_date": "2025-12-31",
                "statement_period": "annual",
                "fiscal_year": 2025,
                "quarters_reported": 4,
                "quarters_covered": 4,
                "is_full_year": True,
                "operating_cash_flow": -22373072000.0,
                "capital_expenditures": -3523379000.0,
                "investing_cash_flow": -1564467000.0,
                "dividends_paid": -8840000000.0,
                "financing_cash_flow": 36302349000.0,
                "net_change_in_cash": 12364810000.0,
                "cash_at_end_of_period": 36465221000.0,
                "free_cash_flow": None,
            }
        ],
        "semantics": {"income": "annual_full_year", "cashflow": "annual_full_year", "balance": "year_end_snapshot"},
        "reporting": {"reporting_cadence": "quarterly", "quarterly_income_convention": "standalone"},
    }

    def test_response_names_template_and_currency(self):
        f = FinancialsResponse.from_dict(self.GENERAL)
        assert f.statement_template == "general"
        assert (f.currency, f.reporting_currency) == ("SAR", "SAR")
        assert f.statement_period == "annual"

    def test_general_rows_expose_the_new_lines(self):
        f = FinancialsResponse.from_dict(self.GENERAL)
        income, balance, cash = f.income_statements[0], f.balance_sheets[0], f.cash_flows[0]
        assert income.cost_of_revenue == 772211000000.0
        assert income.total_revenue - income.cost_of_revenue == income.gross_profit
        assert income.basic_eps == 1.44
        assert income.fiscal_year == 2025
        assert balance.inventories == 70542000000.0
        assert balance.total_current_assets + balance.total_non_current_assets == balance.total_assets
        assert cash.dividends_paid < 0
        assert cash.capital_expenditures is None
        assert income.net_interest_income is None

    def test_bank_rows_expose_bank_lines(self):
        f = FinancialsResponse.from_dict(self.BANK)
        income = f.income_statements[0]
        assert f.statement_template == "bank"
        assert income.net_interest_income == income.interest_income - income.interest_expense
        assert income.cost_of_revenue is None

    def test_rows_from_before_the_lines_still_parse(self):
        f = FinancialsResponse.from_dict(TestFinancialsModel.FINANCIALS_DATA)
        assert f.statement_template is None
        assert f.income_statements[0].cost_of_revenue is None
        assert f.income_statements[0]["net_income"] == 105000000000.0


class TestDividendsModel:
    DIVIDENDS_DATA = {
        "symbol": "2222",
        "current_price": 25.64,
        "trailing_12m_yield": 4.2,
        "trailing_12m_dividends": 1.60,
        "payments_last_year": 4,
        "upcoming": [
            {"value": 0.40, "period": "Q4", "eligibility_date": "2026-03-15"},
        ],
        "history": [
            {"value": 0.40, "period": "Q3", "fiscal_year": 2025, "distribution_date": "2025-10-01"},
        ],
    }

    def test_from_dict(self):
        d = DividendsResponse.from_dict(self.DIVIDENDS_DATA)
        assert d.symbol == "2222"
        assert d.trailing_12m_yield == 4.2
        assert len(d.upcoming) == 1
        assert d.upcoming[0].value == 0.40
        assert len(d.history) == 1
        assert d.history[0].fiscal_year == 2025

    @responses.activate
    def test_client_returns_dividends(self, client):
        responses.add(
            responses.GET,
            f"{client.base_url}/dividends/2222/",
            json=self.DIVIDENDS_DATA,
            status=200,
        )
        result = client.dividends("2222")
        assert isinstance(result, DividendsResponse)
        assert result.trailing_12m_yield == 4.2


class TestAnalyticsModels:
    RATIOS_DATA = {
        "symbol": "1120",
        "rows": [
            {
                "report_date": "2025-12-31",
                "statement_period": "annual",
                "fiscal_year": 2025,
                "fiscal_quarter": 4,
                "ratios": {
                    "roe": 0.214,
                    "custom_sector_ratio_x": 12.5,
                },
                "key_metrics": {
                    "net_income_growth": 0.08,
                    "custom_metric_y": 1.2,
                },
            }
        ],
        "meta": {"period": "annual", "metrics": "core", "warnings": []},
    }

    COMPARE_DATA = {
        "rows": [
            {
                "symbol": "1120",
                "company_name": "Al Rajhi Bank",
                "sector": "Banks",
                "market_cap": 350000000000,
                "current_price": 88.2,
                "coverage": {"quality": "full", "missing": []},
                "ratios": {"pe": 18.2, "pb": 3.1},
                "key_metrics": {"revenue_growth": 0.1},
            }
        ],
        "meta": {"period": "annual", "metrics": "core", "warnings": []},
    }

    def test_ratios_dynamic_keys_do_not_crash_parsing(self):
        resp = RatiosResponse.from_dict(self.RATIOS_DATA)
        assert len(resp.rows) == 1
        assert isinstance(resp.rows[0], RatioRow)
        assert resp.rows[0].ratios["custom_sector_ratio_x"] == 12.5
        assert resp.rows[0].key_metrics["custom_metric_y"] == 1.2
        assert resp.meta["metrics"] == "core"
        assert set(resp.meta.keys()) == {"period", "metrics", "warnings"}

    def test_compare_includes_coverage(self):
        resp = CompareResponse.from_dict(self.COMPARE_DATA)
        assert len(resp.rows) == 1
        assert isinstance(resp.rows[0], CompareRow)
        assert resp.rows[0].coverage["quality"] == "full"
        assert resp.rows[0].ratios["pe"] == 18.2

    def test_ratios_from_dict_accepts_ratios_key(self):
        payload = {
            "symbol": "1120",
            "ratios": self.RATIOS_DATA["rows"],
            "meta": self.RATIOS_DATA["meta"],
        }
        resp = RatiosResponse.from_dict(payload)
        assert len(resp.rows) == 1
        assert resp.rows[0].statement_period == "annual"

    def test_compare_from_dict_accepts_results_key(self):
        payload = {
            "results": self.COMPARE_DATA["rows"],
            "count": len(self.COMPARE_DATA["rows"]),
            "meta": self.COMPARE_DATA["meta"],
        }
        resp = CompareResponse.from_dict(payload)
        assert len(resp.rows) == 1
        assert resp.rows[0].company_name == "Al Rajhi Bank"

    @responses.activate
    def test_client_returns_ratios(self, client):
        responses.add(
            responses.GET,
            f"{client.base_url}/analytics/ratios/1120/",
            json={
                "symbol": "1120",
                "ratios": self.RATIOS_DATA["rows"],
                "meta": self.RATIOS_DATA["meta"],
            },
            status=200,
        )
        result = client.ratios("1120")
        assert isinstance(result, dict)
        assert result["symbol"] == "1120"
        assert "ratios" in result
        assert "meta" in result

    @responses.activate
    def test_client_returns_compare(self, client):
        responses.add(
            responses.GET,
            f"{client.base_url}/analytics/compare/",
            json={
                "results": self.COMPARE_DATA["rows"],
                "count": len(self.COMPARE_DATA["rows"]),
                "meta": self.COMPARE_DATA["meta"],
            },
            status=200,
        )
        result = client.compare(["1120", "1180"])
        assert isinstance(result, dict)
        assert "results" in result
        assert result["results"][0]["company_name"] == "Al Rajhi Bank"


class TestEventsModel:
    EVENTS_DATA = {
        "events": [
            {
                "symbol": "4190",
                "stock_name": "جرير للتسويق",
                "event_type": "FINANCIAL_REPORT",
                "importance": "important",
                "sentiment": "positive",
                "description": "شركة جرير تعلن عن نتائج مالية قياسية",
                "article_date": "2026-01-29T17:10:06+00:00",
            },
        ],
        "count": 1,
        "available_types": ["FINANCIAL_REPORT", "DIVIDEND_ANNOUNCEMENT"],
    }

    def test_from_dict(self):
        resp = EventsResponse.from_dict(self.EVENTS_DATA)
        assert resp.count == 1
        assert len(resp.events) == 1
        assert resp.events[0].event_type == "FINANCIAL_REPORT"
        assert resp.events[0].sentiment == "positive"
        assert resp.available_types == ["FINANCIAL_REPORT", "DIVIDEND_ANNOUNCEMENT"]
        assert resp.events[0].source is None

    def test_official_source(self):
        url = (
            "https://www.saudiexchange.sa/wps/portal/saudiexchange/newsandreports/"
            "issuer-news/issuer-announcements/issuer-announcements-details/"
            "?anId=99646&anCat=1&cs=4090&locale=ar"
        )
        event = Event.from_dict({"event_type": "MARKET_EXPANSION", "source": {"name": "Saudi Exchange", "url": url}})
        assert event.source == {"name": "Saudi Exchange", "url": url}

    @responses.activate
    def test_client_returns_events(self, client):
        responses.add(
            responses.GET,
            f"{client.base_url}/events/",
            json=self.EVENTS_DATA,
            status=200,
        )
        result = client.events()
        assert isinstance(result, EventsResponse)
        assert result.events[0].symbol == "4190"


class TestDictAccessMixin:
    """Test the dict-access mixin used by all models."""

    def test_getitem(self):
        q = Quote.from_dict({"symbol": "2222", "price": 30.0})
        assert q["symbol"] == "2222"

    def test_contains(self):
        q = Quote.from_dict({"symbol": "2222"})
        assert "symbol" in q
        assert "nonexistent" not in q

    def test_get_with_default(self):
        q = Quote.from_dict({"symbol": "2222"})
        assert q.get("symbol") == "2222"
        assert q.get("missing", 42) == 42

    def test_keys_values_items(self):
        data = {"symbol": "2222", "price": 30.0}
        q = Quote.from_dict(data)
        assert set(q.keys()) == set(data.keys())
        assert list(q.values()) == list(data.values())
        assert list(q.items()) == list(data.items())

    def test_missing_key_raises_keyerror(self):
        q = Quote.from_dict({"symbol": "2222"})
        with pytest.raises(KeyError):
            _ = q["nonexistent"]

    def test_optional_fields_default_none(self):
        q = Quote.from_dict({})
        assert q.symbol is None
        assert q.price is None
        assert q.liquidity is None
