from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def setup_function():
    main.faults = main.Faults()


def test_checkout_succeeds_without_faults():
    assert client.get("/checkout").status_code == 200


def test_injected_errors_are_returned_and_counted():
    client.post("/faults", json={"error_rate": 1})
    assert client.get("/checkout").status_code == 500
    assert 'checkout_requests_total{code="500"}' in client.get("/metrics").text


def test_invalid_fault_rate_is_rejected():
    assert client.post("/faults", json={"error_rate": 2}).status_code == 422
