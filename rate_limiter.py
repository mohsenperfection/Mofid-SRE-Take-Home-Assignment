
import threading


class FixedWindowRateLimiter:

    def __init__(self, max_requests=5, window_seconds=60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.clients = {}
        self.lock = threading.Lock()

    def allow_request(self, client_id, now):

        with self.lock:
            window_id = int(now // self.window_seconds)

            current_window, request_count = self.clients.get(
                client_id,
                (window_id, 0)
            )

            if current_window != window_id:
                request_count = 0
                
            if request_count >= self.max_requests:
                return False

            request_count += 1

            self.clients[client_id] = (
                window_id,
                request_count
            )

            return True


class TokenBucketRateLimiter:

    def __init__(self, capacity=10, refill_rate=2):
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.clients = {}
        self.lock = threading.Lock()

    def allow_request(self, client_id, now):

        if now < 0:
            raise ValueError("Time cannot be negative")

        with self.lock:

            tokens, last_refill = self.clients.get(
                client_id,
                (self.capacity, now)
            )

            elapsed_time = now - last_refill

            if elapsed_time < 0:
                raise ValueError("Time cannot go backwards")

            new_tokens = elapsed_time * self.refill_rate

            tokens = min(
                self.capacity,
                tokens + new_tokens
            )

            if tokens >= 1:
                tokens -= 1
                allowed = True
            else:
                allowed = False

            self.clients[client_id] = (
                tokens,
                now
            )

            return allowed




class RedisFixedWindowRateLimiter:

    LUA_SCRIPT = """
    local current = redis.call('INCR', KEYS[1])

    if current == 1 then
        redis.call('EXPIRE', KEYS[1], ARGV[1])
    end

    if current <= tonumber(ARGV[2]) then
        return 1
    else
        return 0
    end
    """

    def __init__(self, redis_client, max_requests=5, window_seconds=60):
        self.redis = redis_client
        self.max_requests = max_requests
        self.window_seconds = window_seconds

        self.script = self.redis.register_script(self.LUA_SCRIPT)

    def allow_request(self, client_id, now):

        window_id = int(now // self.window_seconds)

        key = f"rate_limit:fixed:{client_id}:{window_id}"

        ttl = self.window_seconds - (now % self.window_seconds)

        result = self.script(
            keys=[key],
            args=[max(1, int(ttl)), self.max_requests]
        )

        return bool(result)


class RedisTokenBucketRateLimiter:

    LUA_SCRIPT = """
    local capacity = tonumber(ARGV[1])
    local refill_rate = tonumber(ARGV[2])

    local time = redis.call('TIME')
    local now = tonumber(time[1]) + tonumber(time[2]) / 1000000

    local values = redis.call(
        'HMGET',
        KEYS[1],
        'tokens',
        'last_refill'
    )

    local tokens
    local last_refill

    if values[1] == false then
        tokens = capacity
        last_refill = now
    else
        tokens = tonumber(values[1])
        last_refill = tonumber(values[2])
    end

    local elapsed = math.max(0, now - last_refill)

    tokens = math.min(
        capacity,
        tokens + elapsed * refill_rate
    )

    local allowed = 0

    if tokens >= 1 then
        tokens = tokens - 1
        allowed = 1
    end

    redis.call(
        'HSET',
        KEYS[1],
        'tokens', tokens,
        'last_refill', now
    )

    if refill_rate > 0 then
        local ttl = math.ceil(capacity / refill_rate) + 60
        redis.call('EXPIRE', KEYS[1], ttl)
    end

    return allowed
    """

    def __init__(self, redis_client, capacity=10, refill_rate=2):
        self.redis = redis_client
        self.capacity = capacity
        self.refill_rate = refill_rate

        self.script = self.redis.register_script(self.LUA_SCRIPT)

    def allow_request(self, client_id, now=None):

        key = f"rate_limit:token:{client_id}"

        result = self.script(
            keys=[key],
            args=[self.capacity, self.refill_rate]
        )

        return bool(result)

