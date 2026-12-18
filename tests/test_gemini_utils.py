from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from agents.gemini_utils import generate_content_with_retry


def test_generate_content_retries_transient_error_then_succeeds():
    response = SimpleNamespace(text='{"ok": true}')
    generate = Mock(side_effect=[RuntimeError("503 UNAVAILABLE"), response])
    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate))

    with patch("agents.gemini_utils.time.sleep") as sleep:
        result = generate_content_with_retry(
            client, model="test-model", contents="hello"
        )

    assert result is response
    assert generate.call_count == 2
    sleep.assert_called_once_with(1.0)


def test_generate_content_does_not_retry_non_transient_error():
    generate = Mock(side_effect=ValueError("invalid request"))
    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate))

    with patch("agents.gemini_utils.time.sleep") as sleep:
        with pytest.raises(ValueError, match="invalid request"):
            generate_content_with_retry(
                client, model="test-model", contents="hello"
            )

    assert generate.call_count == 1
    sleep.assert_not_called()


def test_generate_content_stops_after_attempt_limit():
    generate = Mock(side_effect=RuntimeError("503 UNAVAILABLE"))
    client = SimpleNamespace(models=SimpleNamespace(generate_content=generate))

    with patch("agents.gemini_utils.time.sleep"):
        with pytest.raises(RuntimeError, match="503"):
            generate_content_with_retry(
                client, model="test-model", contents="hello", attempts=2
            )

    assert generate.call_count == 2
