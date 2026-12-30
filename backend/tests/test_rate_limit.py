from concurrent.futures import ThreadPoolExecutor

import pytest

from app.rate_limit import RateLimiter


class Clock:
    now = 0.0

    def __call__(self) -> float:
        return self.now


def test_allows_the_limit_then_says_how_long_to_wait():
    clock = Clock()
    limiter = RateLimiter(2, period=60, clock=clock)
    assert limiter.reserve(1) == 0
    clock.now = 10
    assert limiter.reserve(1) == 0

    clock.now = 20
    assert limiter.reserve(1) == 40
    assert limiter.reserve(2) == 50
    clock.now = 59.9
    assert limiter.reserve(1) == 1
    clock.now = 60
    assert limiter.reserve(1) == 0


def test_a_refused_request_uses_up_nothing():
    limiter = RateLimiter(3, clock=Clock())
    limiter.reserve(2)

    assert limiter.reserve(2) > 0
    assert limiter.reserve(1) == 0


def test_more_calls_than_the_limit_can_never_be_reserved():
    with pytest.raises(ValueError, match="More calls"):
        RateLimiter(2).reserve(3)


def test_holds_when_many_requests_arrive_together():
    limiter = RateLimiter(8, clock=Clock())
    with ThreadPoolExecutor(20) as pool:
        waits = list(pool.map(lambda _: limiter.reserve(1), range(200)))

    assert waits.count(0) == 8
