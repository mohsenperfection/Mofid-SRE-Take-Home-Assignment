
import time
import redis

from rate_limiter import RedisTokenBucketRateLimiter
from concurrent.futures import ThreadPoolExecutor

def create_limiter(capacity=10, refill_rate=2):
    client = redis.Redis(
        host="127.0.0.1",
        port=6379,
        decode_responses=True
    )

    limiter = RedisTokenBucketRateLimiter(
        redis_client=client,
        capacity=capacity,
        refill_rate=refill_rate
    )

    return client, limiter


def test_redis_token_bucket_initial_capacity():
    client, limiter = create_limiter(capacity=3, refill_rate=0)
    client_id = "redis-token-initial-test"

    key = f"rate_limit:token:{client_id}"
    client.delete(key)

    for _ in range(3):
        assert limiter.allow_request(client_id) is True

    assert limiter.allow_request(client_id) is False

    client.delete(key)


def test_redis_token_bucket_refills_over_time():
    client, limiter = create_limiter(capacity=2, refill_rate=2)
    client_id = "redis-token-refill-test"

    key = f"rate_limit:token:{client_id}"
    client.delete(key)

    assert limiter.allow_request(client_id) is True
    assert limiter.allow_request(client_id) is True
    assert limiter.allow_request(client_id) is False

    time.sleep(0.6)

    assert limiter.allow_request(client_id) is True

    client.delete(key)


def test_redis_token_bucket_clients_are_independent():
    client, limiter = create_limiter(capacity=1, refill_rate=0)

    client_a = "redis-token-client-a"
    client_b = "redis-token-client-b"

    key_a = f"rate_limit:token:{client_a}"
    key_b = f"rate_limit:token:{client_b}"

    client.delete(key_a, key_b)

    assert limiter.allow_request(client_a) is True
    assert limiter.allow_request(client_a) is False

    assert limiter.allow_request(client_b) is True

    client.delete(key_a, key_b)

def test_redis_token_bucket_concurrent_requests():
    client, limiter = create_limiter(capacity=10, refill_rate=0)
    client_id = "redis-token-concurrent-test"

    key = f"rate_limit:token:{client_id}"
    client.delete(key)

    with ThreadPoolExecutor(max_workers=20) as executor:
        results = list(
            executor.map(
                lambda _: limiter.allow_request(client_id),
                range(20)
            )
        )

    assert sum(results) == 10

    client.delete(key)
