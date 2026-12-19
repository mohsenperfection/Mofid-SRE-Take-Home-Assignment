
from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


def test_fixed_window_greeting_success():

    response = client.get(
        "/api/fixed-window/greeting",
        params={"name": "Alex"},
        headers={"X-Client-Id": "api-test-client-1"}
    )

    assert response.status_code == 200

    assert response.json() == {
        "message": "Hello, Alex!"
    }


def test_fixed_window_rate_limit_exceeded():

    client_id = "api-test-client-2"

    # Send five requests
    for i in range(5):

        response = client.get(
            "/api/fixed-window/greeting",
            params={"name": "Alex"},
            headers={"X-Client-Id": client_id}
        )

        assert response.status_code == 200

    # Send the sixth request
    response = client.get(
        "/api/fixed-window/greeting",
        params={"name": "Alex"},
        headers={"X-Client-Id": client_id}
    )

    assert response.status_code == 429

    assert response.json() == {
        "detail": "Rate limit exceeded"
    }

def test_missing_client_id_returns_400():

    response = client.get(
        "/api/fixed-window/greeting",
        params={"name": "Alex"}
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": "X-Client-Id header is required"
    }

def test_missing_name_returns_400():

    response = client.get(
        "/api/fixed-window/greeting",
        headers={"X-Client-Id": "api-test-client-3"}
    )

    assert response.status_code == 400

    assert response.json() == {
        "detail": "Name is required"
    }


def test_invalid_request_does_not_consume_quota():

    client_id = "api-test-client-4"

    # Send an invalid request
    response = client.get(
        "/api/fixed-window/greeting",
        headers={"X-Client-Id": client_id}
    )

    assert response.status_code == 400

    # Send five valid requests
    for i in range(5):

        response = client.get(
            "/api/fixed-window/greeting",
            params={"name": "Alex"},
            headers={"X-Client-Id": client_id}
        )

        assert response.status_code == 200

    # The sixth valid request must be rejected
    response = client.get(
        "/api/fixed-window/greeting",
        params={"name": "Alex"},
        headers={"X-Client-Id": client_id}
    )

    assert response.status_code == 429


def test_token_bucket_greeting_success():

    response = client.get(
        "/api/token-bucket/greeting",
        params={"name": "Alex"},
        headers={"X-Client-Id": "token-api-client-1"}
    )

    assert response.status_code == 200

    assert response.json() == {
        "message": "Hello, Alex!"
    }


def test_token_bucket_rate_limit_exceeded():

    client_id = "token-api-client-2"

    # Send ten requests
    for i in range(10):

        response = client.get(
            "/api/token-bucket/greeting",
            params={"name": "Alex"},
            headers={"X-Client-Id": client_id}
        )

        assert response.status_code == 200

    # Send the eleventh request
    response = client.get(
        "/api/token-bucket/greeting",
        params={"name": "Alex"},
        headers={"X-Client-Id": client_id}
    )

    assert response.status_code == 429

    assert response.json() == {
        "detail": "Rate limit exceeded"
    }


def test_invalid_token_bucket_request_does_not_consume_tokens():

    client_id = "token-api-client-3"

    # Send an invalid request without a name
    response = client.get(
        "/api/token-bucket/greeting",
        headers={"X-Client-Id": client_id}
    )

    assert response.status_code == 400

    # Send ten valid requests
    for i in range(10):

        response = client.get(
            "/api/token-bucket/greeting",
            params={"name": "Alex"},
            headers={"X-Client-Id": client_id}
        )

        assert response.status_code == 200

    # The eleventh valid request must be rejected
    response = client.get(
        "/api/token-bucket/greeting",
        params={"name": "Alex"},
        headers={"X-Client-Id": client_id}
    )

    assert response.status_code == 429
