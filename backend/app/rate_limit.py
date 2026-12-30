"""A limit on how many calls we make in a period of time."""

import math
import threading
import time
from collections import deque
from collections.abc import Callable


class RateLimiter:
    """Allows `limit` calls in any `period`. Each server process has its own."""

    def __init__(
        self,
        limit: int,
        period: float = 60,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._limit = limit
        self._period = period
        self._clock = clock
        self._calls: deque[float] = deque()
        # FastAPI handles requests in several threads at once.
        self._lock = threading.Lock()

    def reserve(self, calls: int) -> int:
        """Reserve all the calls and return 0, or return the seconds to wait.

        It's all or nothing, so half a plan never uses up the limit.
        """
        if calls > self._limit:
            raise ValueError("More calls than the limit ever allows")
        with self._lock:
            now = self._clock()
            while self._calls and now - self._calls[0] >= self._period:
                self._calls.popleft()
            too_many = len(self._calls) + calls - self._limit
            if too_many > 0:
                wait = self._calls[too_many - 1] + self._period - now
                # Never 0, because that would mean "allowed".
                return max(1, math.ceil(wait))
            self._calls.extend([now] * calls)
            return 0
