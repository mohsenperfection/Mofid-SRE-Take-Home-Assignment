
import os
import time
import redis

from fastapi import FastAPI, Header, HTTPException

from rate_limiter import (
    RedisFixedWindowRateLimiter,
    RedisTokenBucketRateLimiter
)


# Load configuration from environment variables
FIXED_WINDOW_LIMIT = int(
    os.getenv("FIXED_WINDOW_LIMIT", "5")
)

WINDOW_SECONDS = int(
    os.getenv("WINDOW_SECONDS", "60")
)

TOKEN_BUCKET_CAPACITY = int(
    os.getenv("TOKEN_BUCKET_CAPACITY", "10")
)

TOKEN_REFILL_RATE = float(
    os.getenv("TOKEN_REFILL_RATE", "2")
)


# Validate configuration
if FIXED_WINDOW_LIMIT <= 0:
    raise ValueError("FIXED_WINDOW_LIMIT must be positive")

if WINDOW_SECONDS <= 0:
    raise ValueError("WINDOW_SECONDS must be positive")

if TOKEN_BUCKET_CAPACITY <= 0:
    raise ValueError("TOKEN_BUCKET_CAPACITY must be positive")

if TOKEN_REFILL_RATE < 0:
    raise ValueError("TOKEN_REFILL_RATE cannot be negative")


app = FastAPI(title="Rate Limiter API")


# Create Redis connection
redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "127.0.0.1"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    decode_responses=True
)


# Create shared limiter instances
fixed_limiter = RedisFixedWindowRateLimiter(
    redis_client=redis_client,
    max_requests=FIXED_WINDOW_LIMIT,
    window_seconds=WINDOW_SECONDS
)

token_bucket_limiter = RedisTokenBucketRateLimiter(
    redis_client=redis_client,
    capacity=TOKEN_BUCKET_CAPACITY,
    refill_rate=TOKEN_REFILL_RATE
)


@app.get("/api/fixed-window/greeting")
def fixed_window_greeting(
    name: str | None = None,
    x_client_id: str | None = Header(default=None)
):

    if x_client_id is None or not x_client_id.strip():
        raise HTTPException(
            status_code=400,
            detail="X-Client-Id header is required"
        )

    if name is None or not name.strip():
        raise HTTPException(
            status_code=400,
            detail="Name is required"
        )

    allowed = fixed_limiter.allow_request(
        x_client_id.strip(),
        time.time()
    )

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded"
        )

    return {"message": f"Hello, {name.strip()}!"}


@app.get("/api/token-bucket/greeting")
def token_bucket_greeting(
    name: str | None = None,
    x_client_id: str | None = Header(default=None)
):

    if x_client_id is None or not x_client_id.strip():
        raise HTTPException(
            status_code=400,
            detail="X-Client-Id header is required"
        )

    if name is None or not name.strip():
        raise HTTPException(
            status_code=400,
            detail="Name is required"
        )

    allowed = token_bucket_limiter.allow_request(
        x_client_id.strip(),
        time.monotonic()
    )

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded"
        )

    return {"message": f"Hello, {name.strip()}!"}
