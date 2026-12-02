from unittest.mock import patch

import pytest

from src.load import wait_for_db


class FakeConn:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, *args, **kwargs):
        return None


class FlakyEngine:
    """Fails the first `failures` connection attempts, then works."""

    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def connect(self):
        self.calls += 1
        if self.calls <= self.failures:
            raise RuntimeError("could not translate host name \"db\" to address")
        return FakeConn()


def test_waits_until_database_is_ready():
    engine = FlakyEngine(failures=3)
    with patch("src.load.time.sleep") as sleep:
        wait_for_db(engine, retries=10, delay=1)
    assert engine.calls == 4
    assert sleep.call_count == 3


def test_gives_up_after_retries():
    engine = FlakyEngine(failures=99)
    with patch("src.load.time.sleep"):
        with pytest.raises(ConnectionError):
            wait_for_db(engine, retries=3, delay=1)
    assert engine.calls == 3
