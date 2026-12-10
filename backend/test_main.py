"""Unit tests for Express Stadium MVP Backend (LZ-10 & LZ-15)."""

import os
import tempfile
import uuid

import pytest
from fastapi.testclient import TestClient

# Isolate test database in a temporary file before importing app
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["SQLITE_PATH"] = _tmp_db.name
os.environ["WIP_LIMIT"] = "3"

from main import app, init_db  # noqa: E402

init_db()
client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["wip_limit"] == 3
    assert data["database"] in {"sqlite", "postgresql", "pgbouncer+postgresql"}
    assert data["ram_alert_threshold_pct"] == 80
    assert data["rate_limit_rpm"] == 5
    assert "cache_backend" in data


def test_menu_catalog():
    first = client.get("/api/menu")
    assert first.status_code == 200
    items = first.json()
    assert len(items) >= 4
    assert all("price_kzt" in item and item["price_kzt"] > 0 for item in items)
    # EXP-25: Second request must hit cache
    second = client.get("/api/menu")
    assert second.status_code == 200
    assert second.headers.get("x-cache") == "HIT"


def test_create_order_uuid_and_pickup_code_and_status_transition():
    create_resp = client.post(
        "/api/orders",
        json={
            "sector": "Сектор A",
            "seat": "Ряд 12, Место 5",
            "items": [{"menu_item_id": 1, "quantity": 2}],
            "payment_method": "Kaspi QR",
        },
    )
    assert create_resp.status_code == 201
    order = create_resp.json()

    # EXP-19: Verify valid UUIDv4
    parsed_uuid = uuid.UUID(order["id"])
    assert parsed_uuid.version == 4

    # BUG-01 fix: Verify 5-digit pickup code
    assert len(order["pickup_code"]) == 5
    assert order["pickup_code"].isdigit()

    # STRIDE Tampering mitigation: 2 x 2400 KZT = 4800 KZT calculated server-side
    assert order["total_kzt"] == 4800
    assert order["status"] == "new"

    # Transition status: new -> in_progress -> ready
    patch_resp = client.patch(
        f"/api/orders/{order['id']}/status",
        json={"status": "in_progress", "actor": "seller_test"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "in_progress"

    ready_resp = client.patch(
        f"/api/orders/{order['id']}/status",
        json={"status": "ready", "actor": "seller_test"},
    )
    assert ready_resp.status_code == 200
    assert ready_resp.json()["status"] == "ready"


def test_review_pii_redaction_and_ai_classification():
    raw_review = "Оплата через Kaspi QR прошла дважды, позвоните мне +7 701 555 44 33 или test@example.com"
    resp = client.post(
        "/api/reviews",
        json={"text": raw_review, "order_code": "48291"},
    )
    assert resp.status_code == 201
    data = resp.json()

    # EXP-28: Verify zero PII leakage
    assert "[PHONE_REDACTED]" in data["redacted_text"]
    assert "[EMAIL_REDACTED]" in data["redacted_text"]
    assert "701" not in data["redacted_text"]
    assert "test@example.com" not in data["redacted_text"]
    assert data["pii_masked"] is True

    # LZ-12: Verify AI classification taxonomy
    assert data["ai_category"] == "Payment Issue"

    # Strict 5-digit order_code validation (6 digits must be rejected)
    bad_code = client.post(
        "/api/reviews",
        json={"text": "Бургер вкусный", "order_code": "123456"},
    )
    assert bad_code.status_code == 422

    # Random / unrelated text must NOT default to Food Quality (ADR-004 abstention)
    gibberish = client.post(
        "/api/reviews",
        json={"text": "qwerty asdfg 12345 просто набор букв"},
    )
    assert gibberish.status_code == 201
    assert gibberish.json()["ai_category"] == "не уверен"
    assert gibberish.json()["confidence"] < 0.70


def test_antispam_fingerprint_sms_and_cancellation():
    import main as backend_main

    backend_main._ORDER_RATE_BUCKETS.clear()
    backend_main._FINGERPRINT_LAST_ORDER.clear()

    # EXP-18: Request SMS challenge and verify anti-spam duplicate block
    sms_resp = client.post(
        "/api/auth/sms-challenge",
        json={"phone": "+7 701 555 44 33", "client_fingerprint": "fp-device-001"},
    )
    assert sms_resp.status_code == 200
    code = sms_resp.json()["demo_code"]
    assert len(code) == 4 and code.isdigit()

    payload = {
        "sector": "Сектор B",
        "seat": "Ряд 5, Место 9",
        "items": [{"menu_item_id": 2, "quantity": 1}],
        "payment_method": "Kaspi QR",
        "client_fingerprint": "fp-device-001",
        "sms_code": code,
    }
    first = client.post("/api/orders", json=payload)
    assert first.status_code == 201
    order_id = first.json()["id"]

    # Immediate duplicate with same fingerprint must be blocked (429)
    dup = client.post("/api/orders", json=payload)
    assert dup.status_code == 429

    # Order cancellation supported
    cancel = client.patch(
        f"/api/orders/{order_id}/status",
        json={"status": "cancelled", "actor": "customer"},
    )
    assert cancel.status_code == 200
    assert cancel.json()["status"] == "cancelled"


def test_rate_limit_5_requests_per_minute():
    import main as backend_main

    backend_main._ORDER_RATE_BUCKETS.clear()
    backend_main._FINGERPRINT_LAST_ORDER.clear()

    for idx in range(5):
        resp = client.post(
            "/api/orders",
            json={
                "sector": f"Сектор {idx}",
                "seat": f"Ряд {idx + 1}",
                "items": [{"menu_item_id": 5, "quantity": 1}],
                "client_fingerprint": f"fp-unique-device-{idx}",
            },
        )
        assert resp.status_code == 201

    # 6th order within 60 seconds from same IP must return 429 (EXP-20)
    blocked = client.post(
        "/api/orders",
        json={
            "sector": "Сектор X",
            "seat": "Ряд 9",
            "items": [{"menu_item_id": 5, "quantity": 1}],
            "client_fingerprint": "fp-unique-device-99",
        },
    )
    assert blocked.status_code == 429


def test_release2_z_report_json_csv_and_pos_sync():
    json_resp = client.get("/api/reports/z-report")
    assert json_resp.status_code == 200
    data = json_resp.json()
    assert data["pos_sync_mode"] == "variant_b_z_report_csv"
    assert data["total_orders"] >= 1
    assert data["gross_revenue_kzt"] > 0

    csv_resp = client.get("/api/reports/z-report?format=csv")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "gross_revenue_kzt" in csv_resp.text

    sync_resp = client.post("/api/pos/sync")
    assert sync_resp.status_code == 200
    sync_data = sync_resp.json()
    assert sync_data["synced"] is True
    assert sync_data["batch_id"].startswith("Z-")
