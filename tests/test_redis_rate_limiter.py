import time
import redis

from rate_limiter import RedisFixedWindowRateLimiter


def test_redis_fixed_window_limit():

    client = redis.Redis(
        host="127.0.0.1",
        port=6379,
        decode_responses=True
    )

    limiter = RedisFixedWindowRateLimiter(
        redis_client=client,
        max_requests=5,
        window_seconds=60
    )

    client_id = "test-client-redis"

    now = time.time()

    # Clean up previous test data
    window_id = int(now // 60)
    key = f"rate_limit:fixed:{client_id}:{window_id}"
    client.delete(key)

    for _ in range(5):
        assert limiter.allow_request(client_id, now) is True

    assert limiter.allow_request(client_id, now) is False

    client.delete(key)

def test_redis_fixed_window_client_isolation():

    client = redis.Redis(
        host="127.0.0.1",
        port=6379,
        decode_responses=True
    )

    limiter = RedisFixedWindowRateLimiter(
        redis_client=client,
        max_requests=2,
        window_seconds=60
    )

    now = time.time()

    client_a = "test-client-a"
    client_b = "test-client-b"

    window_id = int(now // 60)

    key_a = f"rate_limit:fixed:{client_a}:{window_id}"
    key_b = f"rate_limit:fixed:{client_b}:{window_id}"

    client.delete(key_a, key_b)

    assert limiter.allow_request(client_a, now) is True
    assert limiter.allow_request(client_a, now) is True
    assert limiter.allow_request(client_a, now) is False

    assert limiter.allow_request(client_b, now) is True

    client.delete(key_a, key_b)


def test_redis_fixed_window_client_isolation():

    client = redis.Redis(
        host="127.0.0.1",
        port=6379,
        decode_responses=True
    )

    limiter = RedisFixedWindowRateLimiter(
        redis_client=client,
        max_requests=2,
        window_seconds=60
    )

    now = time.time()

    client_a = "test-client-a"
    client_b = "test-client-b"

    window_id = int(now // 60)

    key_a = f"rate_limit:fixed:{client_a}:{window_id}"
    key_b = f"rate_limit:fixed:{client_b}:{window_id}"

    client.delete(key_a, key_b)

    assert limiter.allow_request(client_a, now) is True
    assert limiter.allow_request(client_a, now) is True
    assert limiter.allow_request(client_a, now) is False

    assert limiter.allow_request(client_b, now) is True

    client.delete(key_a, key_b)
