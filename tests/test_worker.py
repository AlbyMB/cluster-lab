from io import BytesIO
from urllib.error import URLError
from unittest.mock import Mock

import pytest

from worker import hello


def test_worker_retries_until_health_returns(monkeypatch, capsys):
    healthy_response = Mock()
    healthy_response.__enter__ = Mock(return_value=BytesIO(b'{"status": "ok"}'))
    healthy_response.__exit__ = Mock(return_value=None)
    urlopen = Mock(side_effect=[URLError("connection refused"), healthy_response])
    sleep_calls = []

    def stop_after_recovery(seconds):
        sleep_calls.append(seconds)
        if len(sleep_calls) == 2:
            raise KeyboardInterrupt

    monkeypatch.setattr(hello, "urlopen", urlopen)
    monkeypatch.setattr(hello.time, "sleep", stop_after_recovery)

    with pytest.raises(KeyboardInterrupt):
        hello.run_worker("http://coordinator:8000")

    assert urlopen.call_args_list[0].args == ("http://coordinator:8000/health",)
    assert urlopen.call_args_list[0].kwargs == {"timeout": 5}
    assert sleep_calls == [2, 2]
    assert capsys.readouterr().out.splitlines() == [
        "Coordinator unavailable; retrying in 2 seconds.",
        '{"status": "ok"}',
    ]