import threading

from rate_limiter import (
    FixedWindowRateLimiter,
    TokenBucketRateLimiter
)


def test_fixed_window_allows_five_requests():

    limiter = FixedWindowRateLimiter(
        max_requests=5,
        window_seconds=60
    )

    for i in range(5):
        result = limiter.allow_request("client-a", 10)

        assert result is True

def test_fixed_window_rejects_sixth_request():

    limiter = FixedWindowRateLimiter(
        max_requests=5,
        window_seconds=60
    )

    # Send five requests
    for i in range(5):
        result = limiter.allow_request("client-a", 10)
        assert result is True

    # Send the sixth request
    result = limiter.allow_request("client-a", 10)

    assert result is False

def test_fixed_window_resets_after_window():

    limiter = FixedWindowRateLimiter(
        max_requests=5,
        window_seconds=60
    )

    # Fill the first window
    for i in range(5):
        result = limiter.allow_request("client-a", 10)
        assert result is True

    # Sixth request in the first window
    result = limiter.allow_request("client-a", 30)
    assert result is False

    # First request in the next window
    result = limiter.allow_request("client-a", 65)
    assert result is True

def test_fixed_window_clients_are_independent():

    limiter = FixedWindowRateLimiter(
        max_requests=5,
        window_seconds=60
    )

    # Client A sends five requests
    for i in range(5):
        result = limiter.allow_request("client-a", 20)
        assert result is True

    # Client A has exhausted its limit
    result_a = limiter.allow_request("client-a", 20)
    assert result_a is False

    # Client B should have an independent limit
    result_b = limiter.allow_request("client-b", 20)
    assert result_b is True

def test_token_bucket_initial_capacity():

    limiter = TokenBucketRateLimiter(
        capacity=10,
        refill_rate=2
    )

    # Send ten requests
    for i in range(10):
        result = limiter.allow_request("client-a", 10)
        assert result is True

    # The eleventh request must be rejected
    result = limiter.allow_request("client-a", 10)

    assert result is False

def test_token_bucket_refills_over_time():

    limiter = TokenBucketRateLimiter(
        capacity=10,
        refill_rate=2
    )

    # Consume all ten initial tokens
    for i in range(10):
        result = limiter.allow_request("client-a", 10)
        assert result is True

    # Bucket is now empty
    result = limiter.allow_request("client-a", 10)
    assert result is False

    # Three seconds have passed
    result = limiter.allow_request("client-a", 13)
    assert result is True

    # Six tokens were refilled, one was consumed
    remaining_tokens = limiter.clients["client-a"][0]

    assert remaining_tokens == 5

def test_token_bucket_respects_capacity():

    limiter = TokenBucketRateLimiter(
        capacity=10,
        refill_rate=2
    )

    # Send one request
    result = limiter.allow_request("client-a", 10)
    assert result is True

    # Wait for ten seconds
    result = limiter.allow_request("client-a", 20)
    assert result is True

    # Bucket must not exceed its capacity
    remaining_tokens = limiter.clients["client-a"][0]

    assert remaining_tokens == 9
    assert remaining_tokens <= limiter.capacity

def test_token_bucket_clients_are_independent():

    limiter = TokenBucketRateLimiter(
        capacity=10,
        refill_rate=2
    )

    # Client A consumes all ten tokens
    for i in range(10):
        result = limiter.allow_request("client-a", 10)
        assert result is True

    # Client A has no tokens left
    result_a = limiter.allow_request("client-a", 10)
    assert result_a is False

    # Client B has its own full bucket
    result_b = limiter.allow_request("client-b", 10)
    assert result_b is True

    # Client B should have nine tokens remaining
    remaining_tokens = limiter.clients["client-b"][0]
    assert remaining_tokens == 9


def test_fixed_window_concurrent_requests():

    limiter = FixedWindowRateLimiter(
        max_requests=5,
        window_seconds=60
    )

    barrier = threading.Barrier(10)

    results = []
    results_lock = threading.Lock()

    def send_request():

        barrier.wait()

        result = limiter.allow_request(
            "client-a",
            now=10
        )

        with results_lock:
            results.append(result)

    threads = []

    for i in range(10):
        thread = threading.Thread(
            target=send_request
        )

        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    assert results.count(True) == 5
    assert results.count(False) == 5


def test_token_bucket_concurrent_requests():

    limiter = TokenBucketRateLimiter(
        capacity=1,
        refill_rate=0
    )

    barrier = threading.Barrier(2)
    results = []
    results_lock = threading.Lock()

    def send_request():

        barrier.wait()

        result = limiter.allow_request(
            "client-a",
            10
        )

        with results_lock:
            results.append(result)

    threads = []

    for i in range(2):
        thread = threading.Thread(
            target=send_request
        )

        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    assert results.count(True) == 1
    assert results.count(False) == 1

