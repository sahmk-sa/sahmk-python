"""Tests for WebSocket streaming functionality."""

import asyncio
import json
import pytest
from unittest import mock

from sahmk import SahmkClient
from sahmk.client import SahmkError, WS_URL, DEPTH_WS_URL, TRADES_WS_URL


class MockWebSocket:
    """Mock WebSocket connection for testing."""

    def __init__(self, recv_sequence=None, connect_response=None):
        self.recv_sequence = recv_sequence or []
        self.connect_response = connect_response or {"type": "connected"}
        self.sent_messages = []
        self.recv_index = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        return False

    async def recv(self):
        if self.recv_index == 0:
            self.recv_index += 1
            return json.dumps(self.connect_response)
        elif self.recv_index <= len(self.recv_sequence):
            msg = self.recv_sequence[self.recv_index - 1]
            self.recv_index += 1
            return json.dumps(msg)
        await asyncio.sleep(1000)

    async def send(self, message):
        self.sent_messages.append(json.loads(message))

    async def __aiter__(self):
        while True:
            await asyncio.sleep(1000)
            yield ""


class DisconnectingWebSocket(MockWebSocket):
    """WebSocket that disconnects after delivering some messages."""

    def __init__(
        self,
        recv_sequence=None,
        connect_response=None,
        disconnect_after=0,
        disconnect_error=None,
    ):
        super().__init__(recv_sequence, connect_response)
        self.disconnect_after = disconnect_after
        self.disconnect_error = disconnect_error or ConnectionError("Connection lost")
        self._message_count = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._message_count >= self.disconnect_after:
            raise self.disconnect_error
        self._message_count += 1
        if self._message_count <= len(self.recv_sequence):
            return json.dumps(self.recv_sequence[self._message_count - 1])
        raise self.disconnect_error


class TestWebSocketImports:
    """Tests for WebSocket import handling."""

    def test_websocket_missing_import(self, mock_client):
        """Test error when websockets package is not available."""
        with mock.patch.dict("sys.modules", {"websockets": None}):
            with pytest.raises(SahmkError) as exc_info:
                loop = asyncio.new_event_loop()
                try:
                    loop.run_until_complete(mock_client.stream(["2222"], on_quote=mock.AsyncMock()))
                finally:
                    loop.close()

            assert "websockets package required" in str(exc_info.value)


class TestWebSocketStream:
    """Tests for the stream method."""

    @pytest.mark.asyncio
    async def test_stream_initial_connection_error(self, mock_client):
        """Test handling of connection error during initial connection."""
        mock_ws = MockWebSocket(connect_response={"type": "error", "message": "Auth failed"})

        with mock.patch("websockets.connect", return_value=mock_ws):
            with pytest.raises(SahmkError) as exc_info:
                await mock_client.stream(["2222"])

            assert "WebSocket error" in str(exc_info.value)
            assert "Auth failed" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_stream_subscribe_error(self, mock_client):
        """Test handling of subscription error."""
        mock_ws = MockWebSocket(recv_sequence=[{"type": "error", "message": "Invalid symbol"}])

        with mock.patch("websockets.connect", return_value=mock_ws):
            with pytest.raises(SahmkError) as exc_info:
                await mock_client.stream(["INVALID"])

            assert "Subscribe error" in str(exc_info.value)
            assert "Invalid symbol" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_stream_url_construction(self, mock_client):
        """Test that WebSocket URL includes API key."""
        mock_ws = MockWebSocket()

        connect_mock = mock.MagicMock(return_value=mock_ws)

        with mock.patch("websockets.connect", connect_mock):
            try:
                await asyncio.wait_for(
                    mock_client.stream(["2222"]),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

        call_args = connect_mock.call_args
        url = call_args[0][0]
        assert url.startswith(WS_URL)
        assert f"api_key={mock_client.api_key}" in url

    @pytest.mark.asyncio
    async def test_stream_sends_subscribe_message(self, mock_client):
        """Test that subscription message is sent."""
        mock_ws = MockWebSocket(recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}])

        with mock.patch("websockets.connect", return_value=mock_ws):
            try:
                await asyncio.wait_for(
                    mock_client.stream(["2222"]),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

        subscribe_calls = [m for m in mock_ws.sent_messages if m.get("action") == "subscribe"]
        assert len(subscribe_calls) == 1
        assert "2222" in subscribe_calls[0]["symbols"]

    @pytest.mark.asyncio
    async def test_stream_batch_symbol_subscription(self, mock_client):
        """Test that 25 symbols creates 2 subscribe messages."""
        symbols = [str(i) for i in range(25)]

        mock_ws = MockWebSocket(
            recv_sequence=[
                {"type": "subscribed", "symbols": symbols[:20]},
                {"type": "subscribed", "symbols": symbols[20:]},
            ]
        )

        with mock.patch("websockets.connect", return_value=mock_ws):
            try:
                await asyncio.wait_for(
                    mock_client.stream(symbols),
                    timeout=0.2,
                )
            except asyncio.TimeoutError:
                pass

        subscribe_calls = [m for m in mock_ws.sent_messages if m.get("action") == "subscribe"]
        assert len(subscribe_calls) == 2

        assert len(subscribe_calls[0]["symbols"]) == 20
        assert len(subscribe_calls[1]["symbols"]) == 5

    @pytest.mark.asyncio
    async def test_stream_accepts_single_string_symbol(self, mock_client):
        """Passing a single symbol string should subscribe to [symbol], not split characters."""
        mock_ws = MockWebSocket(recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}])

        with mock.patch("websockets.connect", return_value=mock_ws):
            try:
                await asyncio.wait_for(
                    mock_client.stream("2222"),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

        subscribe_calls = [m for m in mock_ws.sent_messages if m.get("action") == "subscribe"]
        assert len(subscribe_calls) == 1
        assert subscribe_calls[0]["symbols"] == ["2222"]

    @pytest.mark.asyncio
    async def test_stream_empty_symbols_raises(self, mock_client):
        """Passing empty string or empty list raises ValueError."""
        with pytest.raises(ValueError, match="At least one symbol"):
            await mock_client.stream("")
        with pytest.raises(ValueError, match="At least one symbol"):
            await mock_client.stream([])

    @pytest.mark.asyncio
    async def test_stream_normalizes_arabic_indic_symbols(self, mock_client):
        """Arabic-Indic digits in symbols should normalize to ASCII digits across stream methods."""
        mock_ws = MockWebSocket(recv_sequence=[{"type": "subscribed", "symbols": ["2222", "1120"]}])

        with mock.patch("websockets.connect", return_value=mock_ws):
            try:
                await asyncio.wait_for(
                    mock_client.stream(["٢٢٢٢", "١١٢٠"]),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

        subscribe_calls = [m for m in mock_ws.sent_messages if m.get("action") == "subscribe"]
        assert len(subscribe_calls) == 1
        assert subscribe_calls[0]["symbols"] == ["2222", "1120"]


class TestWebSocketSuccess:
    """Tests for successful WebSocket operations."""

    @pytest.mark.asyncio
    async def test_stream_successful_subscription(self, mock_client):
        """Test successful subscription flow."""
        mock_ws = MockWebSocket(recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}])

        with mock.patch("websockets.connect", return_value=mock_ws):
            try:
                await asyncio.wait_for(
                    mock_client.stream(["2222"]),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

        subscribe_calls = [m for m in mock_ws.sent_messages if m.get("action") == "subscribe"]
        assert len(subscribe_calls) == 1
        assert "2222" in subscribe_calls[0]["symbols"]

    @pytest.mark.asyncio
    async def test_stream_multiple_symbols(self, mock_client):
        """Test streaming multiple symbols."""
        mock_ws = MockWebSocket(recv_sequence=[{"type": "subscribed", "symbols": ["2222", "1120"]}])

        with mock.patch("websockets.connect", return_value=mock_ws):
            try:
                await asyncio.wait_for(
                    mock_client.stream(["2222", "1120"]),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

        subscribe_calls = [m for m in mock_ws.sent_messages if m.get("action") == "subscribe"]
        assert len(subscribe_calls) == 1
        assert "2222" in subscribe_calls[0]["symbols"]
        assert "1120" in subscribe_calls[0]["symbols"]


class TestWebSocketConstants:
    """Tests for WebSocket constants."""

    def test_ws_url_constant(self):
        """Test that WS_URL is defined correctly."""
        assert WS_URL == "wss://api.sahmk.sa/ws/v1/stocks/"
        assert WS_URL.startswith("wss://")
        assert WS_URL.endswith("/")


class TestWebSocketReconnect:
    """Tests for auto-reconnect behavior."""

    @pytest.mark.asyncio
    async def test_reconnect_disabled_raises_on_disconnect(self, mock_client):
        """With max_reconnect_attempts=-1, disconnect raises immediately."""
        mock_ws = DisconnectingWebSocket(
            recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
            disconnect_after=0,
        )

        with mock.patch("websockets.connect", return_value=mock_ws):
            with pytest.raises(SahmkError) as exc_info:
                await mock_client.stream(
                    ["2222"],
                    max_reconnect_attempts=-1,
                )
            assert "WebSocket disconnected" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_reconnect_exhausts_max_attempts(self, mock_client):
        """After max_reconnect_attempts, raises SahmkError."""
        call_count = 0

        def make_ws(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return DisconnectingWebSocket(
                recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
                disconnect_after=0,
            )

        with mock.patch("websockets.connect", side_effect=make_ws):
            with pytest.raises(SahmkError) as exc_info:
                await mock_client.stream(
                    ["2222"],
                    max_reconnect_attempts=3,
                    initial_reconnect_delay=0.01,
                    max_reconnect_delay=0.02,
                )
            assert "reconnection failed after 3 attempts" in str(exc_info.value)

        # 1 initial + 3 retries = 4 connect calls
        assert call_count == 4

    @pytest.mark.asyncio
    async def test_on_disconnect_callback_called(self, mock_client):
        """on_disconnect is called with the disconnect reason."""
        disconnect_reasons = []

        async def on_disconnect(reason):
            disconnect_reasons.append(reason)

        mock_ws = DisconnectingWebSocket(
            recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
            disconnect_after=0,
        )

        with mock.patch("websockets.connect", return_value=mock_ws):
            with pytest.raises(SahmkError):
                await mock_client.stream(
                    ["2222"],
                    on_disconnect=on_disconnect,
                    max_reconnect_attempts=-1,
                )

        assert len(disconnect_reasons) == 1
        assert "Connection lost" in disconnect_reasons[0]

    @pytest.mark.asyncio
    async def test_on_reconnect_callback_called(self, mock_client):
        """on_reconnect is called with the attempt number before reconnecting."""
        reconnect_attempts = []

        async def on_reconnect(attempt):
            reconnect_attempts.append(attempt)

        call_count = 0

        def make_ws(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return DisconnectingWebSocket(
                recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
                disconnect_after=0,
            )

        with mock.patch("websockets.connect", side_effect=make_ws):
            with pytest.raises(SahmkError):
                await mock_client.stream(
                    ["2222"],
                    on_reconnect=on_reconnect,
                    max_reconnect_attempts=2,
                    initial_reconnect_delay=0.01,
                    max_reconnect_delay=0.02,
                )

        assert reconnect_attempts == [1, 2]

    @pytest.mark.asyncio
    async def test_exponential_backoff_delays(self, mock_client):
        """Verify backoff timing increases exponentially."""
        sleep_durations = []
        original_sleep = asyncio.sleep

        async def mock_sleep(duration):
            sleep_durations.append(duration)
            await original_sleep(0)

        call_count = 0

        def make_ws(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return DisconnectingWebSocket(
                recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
                disconnect_after=0,
            )

        with mock.patch("websockets.connect", side_effect=make_ws):
            with mock.patch("asyncio.sleep", side_effect=mock_sleep):
                with mock.patch("random.uniform", side_effect=lambda low, high: (low + high) / 2):
                    with pytest.raises(SahmkError):
                        await mock_client.stream(
                            ["2222"],
                            max_reconnect_attempts=4,
                            initial_reconnect_delay=1.0,
                            max_reconnect_delay=10.0,
                        )

        assert len(sleep_durations) == 4
        assert sleep_durations[0] == 1.0
        assert sleep_durations[1] == 2.0
        assert sleep_durations[2] == 4.0
        assert sleep_durations[3] == 8.0

    @pytest.mark.asyncio
    async def test_backoff_respects_max_delay(self, mock_client):
        """Backoff should cap at max_reconnect_delay."""
        sleep_durations = []
        original_sleep = asyncio.sleep

        async def mock_sleep(duration):
            sleep_durations.append(duration)
            await original_sleep(0)

        def make_ws(*args, **kwargs):
            return DisconnectingWebSocket(
                recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
                disconnect_after=0,
            )

        with mock.patch("websockets.connect", side_effect=make_ws):
            with mock.patch("asyncio.sleep", side_effect=mock_sleep):
                with mock.patch("random.uniform", side_effect=lambda low, high: (low + high) / 2):
                    with pytest.raises(SahmkError):
                        await mock_client.stream(
                            ["2222"],
                            max_reconnect_attempts=5,
                            initial_reconnect_delay=1.0,
                            max_reconnect_delay=3.0,
                        )

        assert sleep_durations == [1.0, 2.0, 3.0, 3.0, 3.0]

    @pytest.mark.asyncio
    async def test_unlimited_reconnect_default(self, mock_client):
        """max_reconnect_attempts=0 means unlimited. Verify it keeps trying."""
        call_count = 0

        def make_ws(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count > 5:
                raise asyncio.CancelledError("stopping test")
            return DisconnectingWebSocket(
                recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
                disconnect_after=0,
            )

        with mock.patch("websockets.connect", side_effect=make_ws):
            with pytest.raises(asyncio.CancelledError):
                await mock_client.stream(
                    ["2222"],
                    max_reconnect_attempts=0,
                    initial_reconnect_delay=0.01,
                    max_reconnect_delay=0.01,
                )

        assert call_count > 3

    @pytest.mark.asyncio
    async def test_sahmk_error_not_retried(self, mock_client):
        """SahmkError (auth failures etc.) should not trigger reconnect."""
        mock_ws = MockWebSocket(connect_response={"type": "error", "message": "Invalid API key"})

        call_count = 0
        original_connect = mock.MagicMock(return_value=mock_ws)

        def counting_connect(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return mock_ws

        with mock.patch("websockets.connect", side_effect=counting_connect):
            with pytest.raises(SahmkError) as exc_info:
                await mock_client.stream(
                    ["2222"],
                    max_reconnect_attempts=3,
                    initial_reconnect_delay=0.01,
                )
            assert "Invalid API key" in str(exc_info.value)

        assert call_count == 1

    @pytest.mark.asyncio
    async def test_resubscribes_after_reconnect(self, mock_client):
        """After reconnect, all symbols are resubscribed."""
        symbols = ["2222", "1120"]
        all_subscribe_calls = []

        call_count = 0

        class TrackingWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(
                    recv_sequence=[
                        {"type": "subscribed", "symbols": symbols},
                    ]
                )

            def __aiter__(self):
                return self

            async def __anext__(self):
                raise ConnectionError("lost connection")

            async def send(self, message):
                data = json.loads(message)
                self.sent_messages.append(data)
                all_subscribe_calls.append(data)

        def make_ws(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return TrackingWebSocket()

        with mock.patch("websockets.connect", side_effect=make_ws):
            with pytest.raises(SahmkError):
                await mock_client.stream(
                    symbols,
                    max_reconnect_attempts=1,
                    initial_reconnect_delay=0.01,
                )

        subscribe_msgs = [m for m in all_subscribe_calls if m.get("action") == "subscribe"]
        # Should have subscribed on initial + 1 reconnect = 2 subscribe calls
        assert len(subscribe_msgs) == 2
        for msg in subscribe_msgs:
            assert set(msg["symbols"]) == set(symbols)

    @pytest.mark.asyncio
    async def test_stream_reconnects_after_clean_server_close(self, mock_client):
        """A clean server close still triggers reconnect behavior."""

        class CleanCloseWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}])

            def __aiter__(self):
                return self

            async def __anext__(self):
                raise StopAsyncIteration

        call_count = 0

        def make_ws(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return CleanCloseWebSocket()
            raise asyncio.CancelledError("stop test after reconnect attempt")

        with mock.patch("websockets.connect", side_effect=make_ws):
            with pytest.raises(asyncio.CancelledError):
                await mock_client.stream(
                    ["2222"],
                    max_reconnect_attempts=0,
                    initial_reconnect_delay=0.01,
                    max_reconnect_delay=0.01,
                )

        assert call_count == 2

    @pytest.mark.asyncio
    async def test_auth_close_code_4401_is_non_retryable(self, mock_client):
        """Close code 4401 should surface as auth failure without reconnect loop."""

        from websockets.exceptions import ConnectionClosedError
        from websockets.frames import Close

        class AuthCloseWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}])

            def __aiter__(self):
                return self

            async def __anext__(self):
                raise ConnectionClosedError(Close(4401, "auth failed"), None)

        call_count = 0

        def make_ws(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return AuthCloseWebSocket()

        with mock.patch("websockets.connect", side_effect=make_ws):
            with pytest.raises(SahmkError) as exc_info:
                await mock_client.stream(
                    ["2222"],
                    max_reconnect_attempts=3,
                    initial_reconnect_delay=0.01,
                )

        assert "close code 4401" in str(exc_info.value)
        assert exc_info.value.status_code == 4401
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_entitlement_close_code_4403_is_non_retryable(self, mock_client):
        """Close code 4403 should surface as access denial without reconnect."""

        from websockets.exceptions import ConnectionClosedError
        from websockets.frames import Close

        class EntitlementCloseWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}])

            def __aiter__(self):
                return self

            async def __anext__(self):
                raise ConnectionClosedError(Close(4403, "plan required"), None)

        connect_mock = mock.MagicMock(return_value=EntitlementCloseWebSocket())
        with mock.patch("websockets.connect", connect_mock):
            with pytest.raises(SahmkError) as exc_info:
                await mock_client.stream(
                    ["2222"],
                    max_reconnect_attempts=3,
                    initial_reconnect_delay=0.01,
                )

        assert "close code 4403" in str(exc_info.value)
        assert exc_info.value.status_code == 4403
        assert connect_mock.call_count == 1

    @pytest.mark.asyncio
    async def test_uses_connected_limits_for_subscription_chunking(self, mock_client):
        """Chunk subscriptions should honor connected.limits.max_symbols_per_call."""
        symbols = [str(i) for i in range(25)]
        mock_ws = MockWebSocket(
            connect_response={
                "type": "connected",
                "limits": {
                    "max_symbols_per_connection": 100,
                    "max_symbols_per_call": 7,
                    "stream_modes": ["quote"],
                },
            },
            recv_sequence=[
                {"type": "subscribed", "symbols": symbols[0:7]},
                {"type": "subscribed", "symbols": symbols[7:14]},
                {"type": "subscribed", "symbols": symbols[14:21]},
                {"type": "subscribed", "symbols": symbols[21:25]},
            ],
        )

        with mock.patch("websockets.connect", return_value=mock_ws):
            try:
                await asyncio.wait_for(mock_client.stream(symbols), timeout=0.2)
            except asyncio.TimeoutError:
                pass

        subscribe_calls = [m for m in mock_ws.sent_messages if m.get("action") == "subscribe"]
        assert len(subscribe_calls) == 4
        assert [len(call["symbols"]) for call in subscribe_calls] == [7, 7, 7, 4]

    @pytest.mark.asyncio
    async def test_connected_limits_reject_symbols_over_connection_cap(self, mock_client):
        """connected.limits.max_symbols_per_connection should be enforced."""
        symbols = ["2222", "1120", "2010"]
        mock_ws = MockWebSocket(
            connect_response={
                "type": "connected",
                "limits": {"max_symbols_per_connection": 2, "max_symbols_per_call": 2},
            }
        )

        with mock.patch("websockets.connect", return_value=mock_ws):
            with pytest.raises(SahmkError) as exc_info:
                await mock_client.stream(symbols, max_reconnect_attempts=-1)

        assert "Too many symbols for this connection" in str(exc_info.value)
        subscribe_calls = [m for m in mock_ws.sent_messages if m.get("action") == "subscribe"]
        assert subscribe_calls == []


class TestWebSocketErrorSurfacing:
    """Tests for error surfacing (no silent failures)."""

    @pytest.mark.asyncio
    async def test_error_without_on_error_logs_warning(self, mock_client):
        """Errors without on_error callback should log a warning, not be silent."""

        class ErrorWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(
                    recv_sequence=[
                        {"type": "subscribed", "symbols": ["2222"]},
                    ]
                )
                self._iter_count = 0

            def __aiter__(self):
                return self

            async def __anext__(self):
                self._iter_count += 1
                if self._iter_count == 1:
                    return json.dumps({"type": "error", "message": "rate limit warning"})
                raise StopAsyncIteration

        mock_ws = ErrorWebSocket()

        with mock.patch("websockets.connect", return_value=mock_ws):
            with mock.patch("sahmk.client.logger") as mock_logger:
                try:
                    await asyncio.wait_for(
                        mock_client.stream(
                            ["2222"],
                            max_reconnect_attempts=-1,
                        ),
                        timeout=0.2,
                    )
                except (asyncio.TimeoutError, SahmkError):
                    pass

                mock_logger.warning.assert_called()
                warning_msg = mock_logger.warning.call_args[0][1]
                assert "rate limit warning" in warning_msg

    @pytest.mark.asyncio
    async def test_error_with_on_error_dispatches(self, mock_client):
        """Errors with on_error callback should be dispatched."""
        errors_received = []

        async def on_error(data):
            errors_received.append(data)

        class ErrorWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(
                    recv_sequence=[
                        {"type": "subscribed", "symbols": ["2222"]},
                    ]
                )
                self._iter_count = 0

            def __aiter__(self):
                return self

            async def __anext__(self):
                self._iter_count += 1
                if self._iter_count == 1:
                    return json.dumps({"type": "error", "message": "something went wrong"})
                raise StopAsyncIteration

        mock_ws = ErrorWebSocket()

        with mock.patch("websockets.connect", return_value=mock_ws):
            try:
                await asyncio.wait_for(
                    mock_client.stream(
                        ["2222"],
                        on_error=on_error,
                        max_reconnect_attempts=-1,
                    ),
                    timeout=0.2,
                )
            except (asyncio.TimeoutError, SahmkError):
                pass

        assert len(errors_received) == 1
        assert errors_received[0]["message"] == "something went wrong"

    @pytest.mark.asyncio
    async def test_on_disconnect_callback_exception_is_swallowed(self, mock_client):
        """Exceptions in on_disconnect shouldn't crash the reconnect loop."""

        async def bad_on_disconnect(reason):
            raise ValueError("callback crashed")

        call_count = 0

        def make_ws(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return DisconnectingWebSocket(
                recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
                disconnect_after=0,
            )

        with mock.patch("websockets.connect", side_effect=make_ws):
            with pytest.raises(SahmkError):
                await mock_client.stream(
                    ["2222"],
                    on_disconnect=bad_on_disconnect,
                    max_reconnect_attempts=1,
                    initial_reconnect_delay=0.01,
                )

        # Should have attempted reconnect despite callback crash
        assert call_count == 2

    @pytest.mark.asyncio
    async def test_on_reconnect_callback_exception_is_swallowed(self, mock_client):
        """Exceptions in on_reconnect shouldn't crash the reconnect loop."""

        async def bad_on_reconnect(attempt):
            raise ValueError("callback crashed")

        call_count = 0

        def make_ws(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            return DisconnectingWebSocket(
                recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
                disconnect_after=0,
            )

        with mock.patch("websockets.connect", side_effect=make_ws):
            with pytest.raises(SahmkError):
                await mock_client.stream(
                    ["2222"],
                    on_reconnect=bad_on_reconnect,
                    max_reconnect_attempts=2,
                    initial_reconnect_delay=0.01,
                )

        assert call_count == 3


class TestStreamConnectionMethod:
    """Tests for the internal _stream_connection method."""

    @pytest.mark.asyncio
    async def test_stream_connection_raises_on_clean_close(self, mock_client):
        """_stream_connection surfaces clean close so stream() can reconnect."""

        class CleanCloseWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}])

            def __aiter__(self):
                return self

            async def __anext__(self):
                raise StopAsyncIteration

        mock_ws = CleanCloseWebSocket()

        with mock.patch("websockets.connect", return_value=mock_ws):
            with pytest.raises(ConnectionError):
                await mock_client._stream_connection(
                    symbols=["2222"],
                    on_quote=mock.AsyncMock(),
                )

    @pytest.mark.asyncio
    async def test_quote_callback_receives_data(self, mock_client):
        """on_quote callback should receive parsed quote data."""
        quotes = []

        async def on_quote(data):
            quotes.append(data)

        quote_data = {
            "type": "quote",
            "symbol": "2222",
            "data": {"price": 32.50},
        }

        class QuoteWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}])
                self._iter_count = 0

            def __aiter__(self):
                return self

            async def __anext__(self):
                self._iter_count += 1
                if self._iter_count == 1:
                    return json.dumps(quote_data)
                raise StopAsyncIteration

        mock_ws = QuoteWebSocket()

        with mock.patch("websockets.connect", return_value=mock_ws):
            with pytest.raises(ConnectionError):
                await mock_client._stream_connection(
                    symbols=["2222"],
                    on_quote=on_quote,
                )

        assert len(quotes) == 1
        assert quotes[0]["symbol"] == "2222"
        assert quotes[0]["data"]["price"] == 32.50


class TestDepthWebSocketStream:
    """Tests for the stream_depth method."""

    @pytest.mark.asyncio
    async def test_stream_depth_url_construction(self, mock_client):
        """Depth stream should use the dedicated depth WS endpoint."""
        mock_ws = MockWebSocket(
            connect_response={
                "type": "connected",
                "channel": "depth",
                "limits": {
                    "max_symbols_per_connection": 60,
                    "max_symbols_per_call": 20,
                },
            },
            recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
        )

        with mock.patch("websockets.connect", return_value=mock_ws) as connect_mock:
            try:
                await asyncio.wait_for(
                    mock_client.stream_depth(["2222"]),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

        url = connect_mock.call_args[0][0]
        assert url.startswith(DEPTH_WS_URL)
        assert f"api_key={mock_client.api_key}" in url

    @pytest.mark.asyncio
    async def test_stream_depth_subscribe_includes_levels(self, mock_client):
        """Depth subscribe payload should include optional levels."""
        mock_ws = MockWebSocket(
            connect_response={
                "type": "connected",
                "channel": "depth",
                "limits": {
                    "max_symbols_per_connection": 60,
                    "max_symbols_per_call": 20,
                },
            },
            recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
        )

        with mock.patch("websockets.connect", return_value=mock_ws):
            try:
                await asyncio.wait_for(
                    mock_client.stream_depth(["2222"], levels=5),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

        subscribe_calls = [m for m in mock_ws.sent_messages if m.get("action") == "subscribe"]
        assert len(subscribe_calls) == 1
        assert subscribe_calls[0]["symbols"] == ["2222"]
        assert subscribe_calls[0]["levels"] == 5

    @pytest.mark.asyncio
    async def test_stream_depth_forwards_snapshot_before_ack(self, mock_client):
        """Depth snapshots emitted before subscribed ack should reach on_depth."""
        snapshots = []

        async def on_depth(data):
            snapshots.append(data)

        mock_ws = MockWebSocket(
            connect_response={
                "type": "connected",
                "channel": "depth",
                "limits": {
                    "max_symbols_per_connection": 60,
                    "max_symbols_per_call": 20,
                },
            },
            recv_sequence=[
                {
                    "type": "depth_snapshot",
                    "available": True,
                    "symbol": "2222",
                    "best_bid": 26.8,
                    "best_ask": 26.84,
                },
                {"type": "subscribed", "symbols": ["2222"], "total": 1, "limit": 60},
            ],
        )

        with mock.patch("websockets.connect", return_value=mock_ws):
            try:
                await asyncio.wait_for(
                    mock_client.stream_depth(["2222"], on_depth=on_depth),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

        assert len(snapshots) == 1
        assert snapshots[0]["symbol"] == "2222"
        assert snapshots[0]["best_bid"] == 26.8

    @pytest.mark.asyncio
    async def test_depth_callback_receives_streamed_snapshots(self, mock_client):
        """on_depth should receive snapshots after subscribe completes."""
        snapshots = []

        async def on_depth(data):
            snapshots.append(data)

        snapshot = {
            "type": "depth_snapshot",
            "available": True,
            "symbol": "2222",
            "best_bid": 26.8,
            "best_ask": 26.84,
        }

        class DepthWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(
                    connect_response={
                        "type": "connected",
                        "channel": "depth",
                        "limits": {
                            "max_symbols_per_connection": 60,
                            "max_symbols_per_call": 20,
                        },
                    },
                    recv_sequence=[
                        {"type": "subscribed", "symbols": ["2222"]},
                    ],
                )
                self._iter_count = 0

            def __aiter__(self):
                return self

            async def __anext__(self):
                self._iter_count += 1
                if self._iter_count == 1:
                    return json.dumps(snapshot)
                raise StopAsyncIteration

        mock_ws = DepthWebSocket()

        with mock.patch("websockets.connect", return_value=mock_ws):
            with pytest.raises(ConnectionError):
                await mock_client._stream_depth_connection(
                    symbols=["2222"],
                    on_depth=on_depth,
                )

        assert len(snapshots) == 1
        assert snapshots[0]["symbol"] == "2222"
        assert snapshots[0]["best_ask"] == 26.84


class TestTradesWebSocketStream:
    """Tests for the stream_trades method."""

    @pytest.mark.asyncio
    async def test_stream_trades_url_construction(self, mock_client):
        """Trades stream should use the dedicated trades WS endpoint."""
        mock_ws = MockWebSocket(
            connect_response={
                "type": "connected",
                "channel": "trades",
                "limits": {
                    "max_symbols_per_connection": 60,
                    "max_symbols_per_call": 20,
                },
            },
            recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
        )

        with mock.patch("websockets.connect", return_value=mock_ws) as connect_mock:
            try:
                await asyncio.wait_for(
                    mock_client.stream_trades(["2222"]),
                    timeout=0.1,
                )
            except asyncio.TimeoutError:
                pass

        url = connect_mock.call_args[0][0]
        assert url.startswith(TRADES_WS_URL)
        assert f"api_key={mock_client.api_key}" in url

    @pytest.mark.asyncio
    async def test_stream_trades_forwards_snapshot_and_trade(self, mock_client):
        """Trade and snapshot callbacks should receive streamed messages."""
        trades = []
        snapshots = []

        async def on_trade(data):
            trades.append(data)

        async def on_snapshot(data):
            snapshots.append(data)

        trade_msg = {
            "type": "trade",
            "symbol": "2222",
            "price": 26.2,
            "quantity": 1,
            "value": 26.2,
            "side": "buy",
        }
        snapshot_msg = {
            "type": "trades_snapshot",
            "symbol": "2222",
            "count": 1,
            "events": [{"price": 26.2, "quantity": 1, "value": 26.2, "side": "sell"}],
        }

        class TradesWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(
                    connect_response={
                        "type": "connected",
                        "channel": "trades",
                        "limits": {
                            "max_symbols_per_connection": 60,
                            "max_symbols_per_call": 20,
                        },
                    },
                    recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
                )
                self._iter_count = 0

            def __aiter__(self):
                return self

            async def __anext__(self):
                self._iter_count += 1
                if self._iter_count == 1:
                    return json.dumps(snapshot_msg)
                if self._iter_count == 2:
                    return json.dumps(trade_msg)
                raise StopAsyncIteration

        mock_ws = TradesWebSocket()

        with mock.patch("websockets.connect", return_value=mock_ws):
            with pytest.raises(ConnectionError):
                await mock_client._stream_trades_connection(
                    symbols=["2222"],
                    on_trade=on_trade,
                    on_snapshot=on_snapshot,
                )

        assert len(snapshots) == 1
        assert snapshots[0]["symbol"] == "2222"
        assert snapshots[0]["events"][0]["side"] == "sell"
        assert len(trades) == 1
        assert trades[0]["price"] == 26.2
        assert trades[0]["side"] == "buy"

    @pytest.mark.asyncio
    async def test_stream_trades_preserves_nullable_or_missing_side(self, mock_client):
        """Trades WS payloads should preserve side=None and missing side fields."""
        trades = []
        snapshots = []

        async def on_trade(data):
            trades.append(data)

        async def on_snapshot(data):
            snapshots.append(data)

        trade_msg = {
            "type": "trade",
            "symbol": "2222",
            "price": 26.2,
            "quantity": 1,
            "value": 26.2,
        }
        snapshot_msg = {
            "type": "trades_snapshot",
            "symbol": "2222",
            "count": 1,
            "events": [{"price": 26.2, "quantity": 1, "value": 26.2, "side": None}],
        }

        class TradesWebSocket(MockWebSocket):
            def __init__(self):
                super().__init__(
                    connect_response={
                        "type": "connected",
                        "channel": "trades",
                        "limits": {
                            "max_symbols_per_connection": 60,
                            "max_symbols_per_call": 20,
                        },
                    },
                    recv_sequence=[{"type": "subscribed", "symbols": ["2222"]}],
                )
                self._iter_count = 0

            def __aiter__(self):
                return self

            async def __anext__(self):
                self._iter_count += 1
                if self._iter_count == 1:
                    return json.dumps(snapshot_msg)
                if self._iter_count == 2:
                    return json.dumps(trade_msg)
                raise StopAsyncIteration

        mock_ws = TradesWebSocket()

        with mock.patch("websockets.connect", return_value=mock_ws):
            with pytest.raises(ConnectionError):
                await mock_client._stream_trades_connection(
                    symbols=["2222"],
                    on_trade=on_trade,
                    on_snapshot=on_snapshot,
                )

        assert snapshots[0]["events"][0]["side"] is None
        assert "side" not in trades[0]
