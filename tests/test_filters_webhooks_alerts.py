"""Tests for query filters, data_mode, webhooks, alerts, and client housekeeping."""

import json
from urllib.parse import parse_qs, urlparse

import pytest
import responses
import sahmk
from sahmk import SahmkClient, SahmkError
from sahmk.cli import main as cli_main
from sahmk.client import USER_AGENT

BASE = "https://mock-api.sahmk.sa/api/v1"


@pytest.fixture
def client():
    return SahmkClient(api_key="shmk_test", base_url=BASE, retries=0)


def _query(call):
    return {k: v[0] for k, v in parse_qs(urlparse(call.request.url).query).items()}


class TestClientHousekeeping:
    @responses.activate
    def test_user_agent_names_the_sdk_and_version(self, client):
        responses.add(responses.GET, f"{BASE}/quote/2222/", json={"symbol": "2222"})
        client.quote("2222")
        assert USER_AGENT == f"sahmk-python/{sahmk.__version__}"
        assert responses.calls[0].request.headers["User-Agent"] == USER_AGENT

    def test_context_manager_closes_the_session(self):
        with SahmkClient(api_key="shmk_test", base_url=BASE) as client:
            closed = []
            client.session.close = lambda: closed.append(True)
        assert closed == [True]

    def test_cli_version_flag(self, capsys):
        with pytest.raises(SystemExit) as exc:
            cli_main(["--version"])
        assert exc.value.code == 0
        assert sahmk.__version__ in capsys.readouterr().out


class TestDataMode:
    @responses.activate
    def test_quote_sends_data_mode(self, client):
        responses.add(responses.GET, f"{BASE}/quote/2222/", json={"symbol": "2222"})
        client.quote("2222", data_mode="Delayed")
        assert _query(responses.calls[0]) == {"data_mode": "delayed"}

    @responses.activate
    def test_quote_omits_data_mode_by_default(self, client):
        responses.add(responses.GET, f"{BASE}/quote/2222/", json={"symbol": "2222"})
        client.quote("2222")
        assert _query(responses.calls[0]) == {}

    @responses.activate
    def test_quotes_and_market_send_data_mode(self, client):
        responses.add(responses.GET, f"{BASE}/quotes/", json={"quotes": [], "count": 0})
        responses.add(responses.GET, f"{BASE}/market/gainers/", json={"gainers": []})
        client.quotes(["2222"], data_mode="realtime")
        client.gainers(limit=5, index="NOMUC", data_mode="delayed")
        assert _query(responses.calls[0]) == {"identifiers": "2222", "data_mode": "realtime"}
        assert _query(responses.calls[1]) == {"limit": "5", "index": "NOMU", "data_mode": "delayed"}

    @responses.activate
    def test_company_and_intraday_historical_send_data_mode(self, client):
        responses.add(responses.GET, f"{BASE}/company/2222/", json={"symbol": "2222"})
        responses.add(
            responses.GET,
            f"{BASE}/historical/2222/",
            json={"symbol": "2222", "interval": "30min", "data": []},
        )
        client.company("2222", data_mode="delayed")
        client.historical("2222", interval="30min", data_mode="delayed")
        assert _query(responses.calls[0]) == {"data_mode": "delayed"}
        assert _query(responses.calls[1]) == {"interval": "30min", "data_mode": "delayed"}

    @responses.activate
    def test_company_omits_data_mode_by_default(self, client):
        responses.add(responses.GET, f"{BASE}/company/2222/", json={"symbol": "2222"})
        client.company("2222")
        assert _query(responses.calls[0]) == {}

    def test_invalid_data_mode_is_rejected_before_the_request(self, client):
        with pytest.raises(ValueError):
            client.market_summary(data_mode="live")


class TestFilters:
    @responses.activate
    def test_events_filters(self, client):
        responses.add(responses.GET, f"{BASE}/events/", json={"events": [], "count": 0})
        client.events(symbol="2222", limit=10, type="DIVIDEND_ANNOUNCEMENT", importance="Important", offset=20)
        assert _query(responses.calls[0]) == {
            "symbol": "2222",
            "limit": "10",
            "type": "DIVIDEND_ANNOUNCEMENT",
            "importance": "important",
            "offset": "20",
        }

    def test_events_rejects_unknown_importance(self, client):
        with pytest.raises(ValueError):
            client.events(importance="high")

    def test_events_rejects_negative_offset(self, client):
        with pytest.raises(ValueError):
            client.events(offset=-1)

    @responses.activate
    def test_dividends_limit_and_representation(self, client):
        responses.add(responses.GET, f"{BASE}/dividends/2222/", json={"symbol": "2222"})
        client.dividends("2222", limit=25, representation="clean")
        assert _query(responses.calls[0]) == {"limit": "25", "representation": "clean"}

    @responses.activate
    def test_dividends_offset_pages(self, client):
        responses.add(
            responses.GET,
            f"{BASE}/dividends/7010/",
            json={"symbol": "7010", "history": [], "total": 92, "limit": 50, "offset": 50, "has_more": False},
        )
        result = client.dividends("7010", limit=50, offset=50)
        assert _query(responses.calls[0]) == {"limit": "50", "offset": "50"}
        assert (result.total, result.limit, result.offset, result.has_more) == (92, 50, 50, False)

    def test_dividends_rejects_negative_offset(self, client):
        with pytest.raises(ValueError):
            client.dividends("2222", offset=-1)

    def test_dividends_rejects_unknown_representation(self, client):
        with pytest.raises(ValueError):
            client.dividends("2222", representation="compact")

    @responses.activate
    def test_historical_says_when_the_latest_bars_are_missing(self, client):
        responses.add(
            responses.GET,
            f"{BASE}/historical/2222/",
            json={"symbol": "2222", "data": [], "total": 1240, "limit": 500, "offset": 0, "has_more": True},
        )
        result = client.historical("2222", from_date="2022-01-01")
        assert (result.total, result.limit, result.offset, result.has_more) == (1240, 500, 0, True)

    @responses.activate
    def test_corporate_actions_bonus_and_split(self, client):
        bonus = {
            "id": "ca_1",
            "type": "BONUS_ISSUE",
            "status": "completed",
            "adjustment_date": "2026-04-06",
            "shares_before": 3000000000,
            "shares_after": 4000000000,
            "bonus_shares": 1,
            "for_each_existing_shares": 3,
            "terms": {"shares_per_existing_share": 0.333333, "other_shares": 0},
            "securities": [{"role": "issuer", "symbol": "1010"}],
            "components": [],
        }
        split = {
            "id": "ca_2",
            "type": "SHARE_SPLIT",
            "par_before": 10,
            "par_after": 1,
            "new_shares_for_each_existing": 10,
        }
        responses.add(
            responses.GET,
            f"{BASE}/corporate-actions/",
            json={"symbol": "1010", "market": "TASI", "actions": [bonus, split]},
        )
        result = client.corporate_actions("١٠١٠", type="bonus_issue")
        assert _query(responses.calls[0]) == {"symbol": "1010", "type": "BONUS_ISSUE"}
        assert result.market == "TASI"
        first, second = result.actions
        assert (first.bonus_shares, first.for_each_existing_shares, first.shares_after) == (1, 3, 4000000000)
        assert first.securities[0]["role"] == "issuer"
        assert first["adjustment_date"] == "2026-04-06"
        assert (second.par_before, second.par_after, second.new_shares_for_each_existing) == (10, 1, 10)
        assert second.bonus_shares is None and second.securities == []

    @responses.activate
    def test_corporate_actions_omits_type_by_default(self, client):
        responses.add(responses.GET, f"{BASE}/corporate-actions/", json={"symbol": "2222", "actions": []})
        assert client.corporate_actions("2222").actions == []
        assert _query(responses.calls[0]) == {"symbol": "2222"}

    def test_corporate_actions_needs_a_symbol(self, client):
        with pytest.raises(ValueError):
            client.corporate_actions(" ")

    @responses.activate
    def test_financials_limit(self, client):
        responses.add(responses.GET, f"{BASE}/financials/2222/", json={"symbol": "2222"})
        client.financials("2222", period="quarterly", limit=8)
        assert _query(responses.calls[0]) == {"period": "quarterly", "limit": "8"}

    @responses.activate
    def test_ratios_include_partial_and_compare_strict(self, client):
        responses.add(responses.GET, f"{BASE}/analytics/ratios/1120/", json={"symbol": "1120"})
        responses.add(responses.GET, f"{BASE}/analytics/compare/", json={"results": []})
        client.ratios("1120", include_partial=True)
        client.compare(["1120", "1180"], strict=True)
        assert _query(responses.calls[0])["include_partial"] == "true"
        assert _query(responses.calls[1]) == {
            "symbols": "1120,1180",
            "metrics": "core",
            "strict": "true",
        }

    @responses.activate
    def test_compare_omits_strict_by_default(self, client):
        responses.add(responses.GET, f"{BASE}/analytics/compare/", json={"results": []})
        client.compare("1120,1180")
        assert "strict" not in _query(responses.calls[0])


class TestWebhooks:
    @responses.activate
    def test_create_list_verify_delete(self, client):
        responses.add(
            responses.POST,
            f"{BASE}/webhooks/",
            json={"id": 7, "signing_secret": "whsec_x"},
            status=201,
        )
        responses.add(responses.GET, f"{BASE}/webhooks/", json={"webhooks": [{"id": 7}]})
        responses.add(responses.POST, f"{BASE}/webhooks/7/verify/", json={"verified": True})
        responses.add(responses.DELETE, f"{BASE}/webhooks/7/", json={"message": "deleted"})

        created = client.create_webhook(" https://example.com/hook ", name="Prod")
        assert created["signing_secret"] == "whsec_x"
        assert json.loads(responses.calls[0].request.body) == {
            "url": "https://example.com/hook",
            "name": "Prod",
        }
        assert client.webhooks()["webhooks"] == [{"id": 7}]
        assert client.verify_webhook(7)["verified"] is True
        assert client.delete_webhook(7) == {"message": "deleted"}

    @responses.activate
    def test_test_webhook(self, client):
        responses.add(responses.POST, f"{BASE}/webhooks/7/test-delivery/", json={"delivered": True, "status_code": 200})
        assert client.test_webhook(7)["delivered"] is True
        assert responses.calls[0].request.body is None
        client.test_webhook(7, symbol="1120")
        assert json.loads(responses.calls[1].request.body) == {"symbol": "1120"}

    @responses.activate
    def test_test_webhook_failure_keeps_the_reason(self, client):
        responses.add(
            responses.POST,
            f"{BASE}/webhooks/7/test-delivery/",
            json={"delivered": False, "status_code": 500, "last_error": "HTTP 500"},
            status=400,
        )
        with pytest.raises(SahmkError) as exc:
            client.test_webhook(7)
        assert exc.value.status_code == 400
        assert exc.value.response.json()["last_error"] == "HTTP 500"

    def test_create_webhook_needs_a_url(self, client):
        with pytest.raises(ValueError):
            client.create_webhook("  ")

    def test_webhook_id_must_be_positive(self, client):
        with pytest.raises(ValueError):
            client.delete_webhook(0)


class TestAlerts:
    @responses.activate
    def test_alert_symbol_context(self, client):
        responses.add(responses.GET, f"{BASE}/alerts/symbol-context/", json={"symbols": [{"symbol": "2222"}]})
        assert client.alert_symbol_context(["2222", " ١١٢٠ "])["symbols"][0]["symbol"] == "2222"
        assert _query(responses.calls[0]) == {"symbols": "2222,1120"}
        client.alert_symbol_context("2222, 1120")
        assert _query(responses.calls[1]) == {"symbols": "2222,1120"}

    def test_alert_symbol_context_needs_a_symbol(self, client):
        with pytest.raises(ValueError):
            client.alert_symbol_context([])

    @responses.activate
    def test_create_alert_sends_only_what_was_given(self, client):
        responses.add(responses.POST, f"{BASE}/alerts/", json={"id": 3}, status=201)
        client.create_alert("price_above", 30, symbol="2222", webhook_id=7, once=False)
        assert json.loads(responses.calls[0].request.body) == {
            "condition": "price_above",
            "value": 30,
            "symbol": "2222",
            "webhook_id": 7,
            "once": False,
        }

    def test_create_alert_needs_condition_and_value(self, client):
        with pytest.raises(ValueError):
            client.create_alert("", 30)
        with pytest.raises(ValueError):
            client.create_alert("price_above", None)

    @responses.activate
    def test_list_get_move_delete(self, client):
        responses.add(responses.GET, f"{BASE}/alerts/", json={"alerts": []})
        responses.add(responses.GET, f"{BASE}/alerts/3/", json={"id": 3})
        responses.add(responses.PATCH, f"{BASE}/alerts/3/", json={"id": 3, "workspace_id": None})
        responses.add(responses.DELETE, f"{BASE}/alerts/3/", json={"message": "deleted"})

        client.alerts(status="paused")
        assert _query(responses.calls[0]) == {"status": "paused"}
        assert client.alert(3) == {"id": 3}
        client.move_alert(3, None)
        assert json.loads(responses.calls[2].request.body) == {"workspace_id": None}
        assert client.delete_alert(3) == {"message": "deleted"}

    def test_alerts_rejects_unknown_status(self, client):
        with pytest.raises(ValueError):
            client.alerts(status="done")

    @responses.activate
    def test_alert_writes_are_not_retried_on_server_error(self):
        client = SahmkClient(api_key="shmk_test", base_url=BASE, retries=3, backoff_factor=0.01)
        responses.add(responses.POST, f"{BASE}/alerts/", json={"error": "boom"}, status=500)
        with pytest.raises(sahmk.SahmkError):
            client.create_alert("price_above", 30, symbol="2222")
        assert len(responses.calls) == 1


class TestCompaniesCli:
    @responses.activate
    def test_companies_command(self, capsys):
        responses.add(
            responses.GET,
            f"{BASE}/companies/",
            json={"results": [{"symbol": "2222"}], "count": 1, "total": 1},
        )
        code = cli_main(["--api-key", "shmk_test", "--base-url", BASE, "companies", "--search", "aram", "--limit", "5"])
        assert code == 0
        assert _query(responses.calls[0]) == {"limit": "5", "offset": "0", "search": "aram"}
        assert json.loads(capsys.readouterr().out)["count"] == 1
