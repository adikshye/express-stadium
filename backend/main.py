"""Express Stadium MVP Backend (FastAPI + SQLite/PostgreSQL fallback).

Implements:
- GET  /api/health              : Service & DB health check
- GET  /api/menu                : Authoritative stadium food catalog
- GET  /api/orders              : List active & completed orders (Kanban feed)
- POST /api/orders              : Create order with server-side pricing, UUIDv4 (EXP-19) & 5-digit pickup code
- PATCH /api/orders/{id}/status : Transition order status with WIP Limit = 3 enforcement (ADR-001) & Audit Log (EXP-10)
- GET  /api/reviews             : List classified fan reviews
- POST /api/reviews             : Scrub PII ([PHONE_REDACTED], [EMAIL_REDACTED]) (EXP-28) & AI 4-category classification (LZ-12)
"""

from __future__ import annotations

import ctypes
import hashlib
import json
import os
import random
import re
import sqlite3
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Tuple

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

WIP_LIMIT = int(os.getenv("WIP_LIMIT", "3"))
DB_PATH = os.getenv("SQLITE_PATH", str(Path(__file__).parent / "express_mvp.db"))
RATE_LIMIT_MAX_REQUESTS = int(os.getenv("RATE_LIMIT_MAX_REQUESTS", "5"))
RATE_LIMIT_WINDOW_SECONDS = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))
MENU_CACHE_TTL_SECONDS = int(os.getenv("MENU_CACHE_TTL_SECONDS", "60"))
RAM_ALERT_THRESHOLD_PCT = int(os.getenv("RAM_ALERT_THRESHOLD_PCT", "80"))
AI_CLASSIFIER_ENABLED = os.getenv("AI_CLASSIFIER_ENABLED", "true").lower() == "true"

# EXP-20: Sliding-window rate limiter store (IP -> timestamps)
_ORDER_RATE_BUCKETS: Dict[str, Deque[float]] = defaultdict(deque)
# EXP-18: Anti-spam fingerprint deduplication & SMS verification codes
_FINGERPRINT_LAST_ORDER: Dict[str, Tuple[str, float]] = {}
_SMS_CHALLENGES: Dict[str, Tuple[str, float]] = {}
# EXP-25: In-memory TTL cache fallback when Redis is not reachable
_MENU_MEM_CACHE: Dict[str, Any] = {"data": None, "expires_at": 0.0}

MENU_SEED: List[Dict[str, Any]] = [
    {
        "id": 1,
        "name": "Express Smash Бургер",
        "category": "Бургеры",
        "description": "Двойная говяжья котлета, выдержанный чеддер, маринованные огурцы, соус в бриоши",
        "price_kzt": 2400,
        "prep_minutes": 6,
        "available": True,
    },
    {
        "id": 2,
        "name": "Стадионный Гриль Хот-дог",
        "category": "Закуски",
        "description": "Говяжья сосиска на гриле, карамелизованный лук, хрустящий шалот, зернистая горчица",
        "price_kzt": 1500,
        "prep_minutes": 4,
        "available": True,
    },
    {
        "id": 3,
        "name": "Крылышки BBQ + Картофель Фри",
        "category": "Комбо",
        "description": "Хрустящие крылышки в глазури BBQ, порция картофеля фри и чесночный соус",
        "price_kzt": 2900,
        "prep_minutes": 7,
        "available": True,
    },
    {
        "id": 4,
        "name": "Комбо Болельщика",
        "category": "Комбо",
        "description": "Express Smash Бургер, картофель фри и охлажденный напиток 0.5 л",
        "price_kzt": 3400,
        "prep_minutes": 7,
        "available": True,
    },
    {
        "id": 5,
        "name": "Ягодный Лимонад / Кола 0.5л",
        "category": "Напитки",
        "description": "Охлажденный газированный напиток со льдом и свежим лимоном в герметичном стакане",
        "price_kzt": 850,
        "prep_minutes": 2,
        "available": True,
    },
    {
        "id": 6,
        "name": "Картофель Фри XL",
        "category": "Закуски",
        "description": "Золотистый картофель с морской солью и специями в удобном картонном лотке",
        "price_kzt": 1100,
        "prep_minutes": 4,
        "available": True,
    },
]

ALLOWED_STATUSES = {"new", "in_progress", "ready", "completed", "cancelled"}

PHONE_REGEX = re.compile(
    r"(?:\+7|8|7)[\s\-()]*(?:\d[\s\-()]*){10}"
    r"|\b\d{3}[\s\-]\d{3}[\s\-]\d{2}[\s\-]\d{2}\b"
)
EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")


def scrub_pii(text: str) -> tuple[str, bool]:
    """EXP-28: Mask phone numbers and emails before AI classification."""
    masked = False
    cleaned = PHONE_REGEX.sub("[PHONE_REDACTED]", text)
    if cleaned != text:
        masked = True
    cleaned_email = EMAIL_REGEX.sub("[EMAIL_REDACTED]", cleaned)
    if cleaned_email != cleaned:
        masked = True
    return cleaned_email, masked


def classify_review_ai(clean_text: str) -> tuple[str, float]:
    """LZ-12 / ADR-004: 4-category review classifier with feature-flag and 'не уверен' fallback."""
    if not AI_CLASSIFIER_ENABLED:
        return "manual_triage", 0.0

    lower = clean_text.lower()
    payment_kw = [
        "kaspi", "каспи", "оплат", "чек", "төлем", "списал", "qr", "кьюар",
        "деньг", "возврат", "ақша", "банк", "терминал", "payment", "комисс",
    ]
    bug_kw = [
        "баг", "ошибк", "завис", "не открыв", "экран", "код не", "қате",
        "кнопк", "приложен", "сайт", "тормоз", "вылет", "bug", "crash", "загруз", "таймер", "не работа",
    ]
    staff_kw = [
        "кассир", "продав", "персонал", "груб", "вежлив", "очеред", "сатушы",
        "қызметкер", "выдач", "хам", "быстро выдал", "обслужив", "staff", "сотрудник",
    ]
    food_kw = [
        "бургер", "хот-дог", "хотдог", "фри", "картош", "крылышк", "қанат", "еда",
        "тамақ", "тамак", "тағам", "тагам", "вкус", "дәм", "дам", "холодн", "суық",
        "суык", "горяч", "ыстық", "ыстык", "тёпл", "тепл", "соус", "напит", "сусын",
        "лимонад", "кола", "комбо", "котлет", "булочк", "нан", "порц", "пережар",
        "сыр", "сладк", "тәтті", "свеж", "балғын", "ет",
    ]

    scored = [
        ("App Bug", sum(1 for k in bug_kw if k in lower), 0.91),
        ("Payment Issue", sum(1 for k in payment_kw if k in lower), 0.94),
        ("Staff", sum(1 for k in staff_kw if k in lower), 0.89),
        ("Food Quality", sum(1 for k in food_kw if k in lower), 0.92),
    ]
    scored.sort(key=lambda item: item[1], reverse=True)
    if scored[0][1] > 0:
        # ADR-004 abstention rule: if top-2 categories tie closely, flag as uncertain
        if scored[1][1] == scored[0][1] and scored[0][1] == 1 and len(lower.split()) <= 5:
            return "не уверен", 0.55
        return scored[0][0], scored[0][2]
    return "не уверен", 0.35


def get_ram_usage_percent() -> float:
    """EXP-27: Cross-platform RAM utilization percentage for Uptime Kuma 80% alert."""
    if os.name == "nt":
        try:
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]

            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                return float(stat.dwMemoryLoad)
        except Exception:
            pass
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as fh:
            info = {}
            for line in fh:
                parts = line.split(":")
                if len(parts) == 2:
                    info[parts[0].strip()] = int(parts[1].strip().split()[0])
            total = info.get("MemTotal", 0)
            avail = info.get("MemAvailable", info.get("MemFree", 0))
            if total > 0:
                return round(((total - avail) / total) * 100.0, 1)
    except Exception:
        pass
    return 0.0


def get_cached_menu() -> Tuple[List[Dict[str, Any]], str, str]:
    """EXP-25: Fetch menu from Redis cache if configured, else in-memory TTL cache."""
    redis_url = os.getenv("REDIS_URL", "")
    if redis_url:
        try:
            import redis  # type: ignore

            client = redis.from_url(redis_url, socket_connect_timeout=1)
            raw = client.get("express:menu:v1")
            if raw:
                return json.loads(raw), "HIT", "redis"
            client.setex("express:menu:v1", MENU_CACHE_TTL_SECONDS, json.dumps(MENU_SEED, ensure_ascii=False))
            return MENU_SEED, "MISS", "redis"
        except Exception:
            pass

    now = time.monotonic()
    if _MENU_MEM_CACHE["data"] is not None and now < _MENU_MEM_CACHE["expires_at"]:
        return _MENU_MEM_CACHE["data"], "HIT", "memory_ttl"
    _MENU_MEM_CACHE["data"] = MENU_SEED
    _MENU_MEM_CACHE["expires_at"] = now + MENU_CACHE_TTL_SECONDS
    return MENU_SEED, "MISS", "memory_ttl"


def check_rate_limit(client_ip: str) -> None:
    """EXP-20: Enforce max 5 order requests per minute per IP."""
    if os.getenv("RATE_LIMIT_ENABLED", "true").lower() != "true":
        return
    now = time.monotonic()
    bucket = _ORDER_RATE_BUCKETS[client_ip]
    while bucket and (now - bucket[0]) > RATE_LIMIT_WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_MAX_REQUESTS:
        raise HTTPException(
            status_code=429,
            detail=f"Слишком много заказов с одного устройства (лимит {RATE_LIMIT_MAX_REQUESTS} в минуту). Попробуйте через минуту.",
        )
    bucket.append(now)


def get_db_backend() -> str:
    """EXP-26: Detect PostgreSQL/PgBouncer availability; fall back automatically to SQLite."""
    db_url = os.getenv("PGBOUNCER_URL") or os.getenv("DATABASE_URL", "")
    if db_url.startswith("postgres"):
        try:
            import psycopg2  # type: ignore

            conn = psycopg2.connect(db_url, connect_timeout=2)
            conn.close()
            return "pgbouncer+postgresql" if ":6432" in db_url else "postgresql"
        except Exception:
            return "sqlite"
    return "sqlite"


def get_sqlite_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_sqlite_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id TEXT PRIMARY KEY,
            pickup_code TEXT NOT NULL,
            sector TEXT NOT NULL,
            seat TEXT NOT NULL,
            items_json TEXT NOT NULL,
            total_kzt INTEGER NOT NULL,
            payment_method TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT NOT NULL,
            action TEXT NOT NULL,
            actor TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS reviews (
            id TEXT PRIMARY KEY,
            order_code TEXT,
            redacted_text TEXT NOT NULL,
            pii_masked INTEGER NOT NULL,
            ai_category TEXT NOT NULL,
            confidence REAL NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


class OrderItemInput(BaseModel):
    menu_item_id: int
    quantity: int = Field(..., ge=1, le=20)


class OrderCreateRequest(BaseModel):
    sector: str = Field(default="Стойка Express A", min_length=1, max_length=40)
    seat: str = Field(default="Самовывоз", min_length=1, max_length=40)
    items: List[OrderItemInput] = Field(..., min_length=1)
    payment_method: str = Field(default="Kaspi QR")
    pickup_slot: str = Field(default="now", max_length=30)
    client_fingerprint: Optional[str] = Field(default=None, max_length=128)
    sms_code: Optional[str] = Field(default=None, max_length=8)


class SmsChallengeRequest(BaseModel):
    phone: str = Field(..., min_length=6, max_length=24)
    client_fingerprint: Optional[str] = Field(default=None, max_length=128)


class OrderStatusUpdateRequest(BaseModel):
    status: str
    actor: str = Field(default="seller_kanban")


class ReviewCreateRequest(BaseModel):
    text: str = Field(..., min_length=3, max_length=1000)
    order_code: Optional[str] = Field(default=None, pattern=r"^\d{5}$")


app = FastAPI(
    title="Express Stadium API",
    version="2.0.0",
    description="MVP backend for stadium food pre-order without queues (LZ-15)",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()


@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    ram_pct = get_ram_usage_percent()
    _, _, cache_backend = get_cached_menu()
    return {
        "status": "ok",
        "service": "express-stadium-backend",
        "database": get_db_backend(),
        "cache_backend": cache_backend,
        "wip_limit": WIP_LIMIT,
        "rate_limit_rpm": RATE_LIMIT_MAX_REQUESTS,
        "ram_percent": ram_pct,
        "ram_alert_threshold_pct": RAM_ALERT_THRESHOLD_PCT,
        "ram_alert_active": ram_pct >= RAM_ALERT_THRESHOLD_PCT,
        "ai_classifier_enabled": AI_CLASSIFIER_ENABLED,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/api/auth/sms-challenge")
def request_sms_challenge(payload: SmsChallengeRequest) -> Dict[str, Any]:
    """EXP-18: Issue short-lived 4-digit anti-spam verification code."""
    digits = re.sub(r"\D", "", payload.phone)
    if len(digits) < 10:
        raise HTTPException(status_code=400, detail="Введите корректный номер телефона")
    code = f"{random.randint(1000, 9999)}"
    key = payload.client_fingerprint or digits
    _SMS_CHALLENGES[key] = (code, time.monotonic() + 300)
    return {
        "sent": True,
        "expires_in_seconds": 300,
        "demo_code": code,
    }


@app.get("/api/menu")
def get_menu(response: Response) -> List[Dict[str, Any]]:
    menu_data, cache_status, cache_backend = get_cached_menu()
    response.headers["X-Cache"] = cache_status
    response.headers["X-Cache-Backend"] = cache_backend
    return menu_data


@app.get("/api/orders")
def list_orders() -> Dict[str, Any]:
    conn = get_sqlite_conn()
    rows = conn.execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()
    conn.close()
    orders = []
    in_progress_count = 0
    for row in rows:
        item = dict(row)
        item["items"] = json.loads(item.pop("items_json"))
        if item["status"] == "in_progress":
            in_progress_count += 1
        orders.append(item)
    return {
        "orders": orders,
        "wip_count": in_progress_count,
        "wip_limit": WIP_LIMIT,
    }


@app.post("/api/orders", status_code=201)
def create_order(payload: OrderCreateRequest, request: Request) -> Dict[str, Any]:
    # EXP-20: Rate Limiting (5 req/min per IP)
    client_ip = request.client.host if request.client else "unknown"
    check_rate_limit(client_ip)

    # EXP-18: Anti-spam fingerprint validation & duplicate burst protection
    fp = payload.client_fingerprint or request.headers.get("X-Client-Fingerprint")
    if fp is not None:
        if len(fp.strip()) < 8:
            raise HTTPException(status_code=400, detail="Некорректный идентификатор устройства (anti-spam)")
        payload_sig = hashlib.sha256(
            json.dumps(
                {
                    "sector": payload.sector.strip(),
                    "seat": payload.seat.strip(),
                    "items": [i.model_dump() for i in payload.items],
                },
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()
        last = _FINGERPRINT_LAST_ORDER.get(fp)
        now_mono = time.monotonic()
        if last and last[0] == payload_sig and (now_mono - last[1]) < 10.0:
            raise HTTPException(
                status_code=429,
                detail="Повторный одинаковый заказ обнаружен. Подождите 10 секунд перед повторной отправкой.",
            )
        if payload.sms_code:
            challenge = _SMS_CHALLENGES.get(fp)
            if not challenge or challenge[0] != payload.sms_code or now_mono > challenge[1]:
                raise HTTPException(status_code=400, detail="Неверный или просроченный SMS-код подтверждения")
        _FINGERPRINT_LAST_ORDER[fp] = (payload_sig, now_mono)

    menu_by_id = {item["id"]: item for item in MENU_SEED}
    resolved_items = []
    total_kzt = 0

    # STRIDE Tampering mitigation: always compute totals strictly from server-side menu prices
    for entry in payload.items:
        menu_item = menu_by_id.get(entry.menu_item_id)
        if not menu_item:
            raise HTTPException(status_code=404, detail=f"Menu item {entry.menu_item_id} not found")
        line_total = menu_item["price_kzt"] * entry.quantity
        total_kzt += line_total
        resolved_items.append(
            {
                "menu_item_id": menu_item["id"],
                "name": menu_item["name"],
                "unit_price_kzt": menu_item["price_kzt"],
                "quantity": entry.quantity,
                "subtotal_kzt": line_total,
            }
        )

    order_id = str(uuid.uuid4())  # EXP-19: UUIDv4 prevents sequential ID enumeration
    pickup_code = f"{random.randint(10000, 99999)}"  # BUG-01 fix: deterministic 5-digit code
    now = datetime.now(timezone.utc).isoformat()

    conn = get_sqlite_conn()
    conn.execute(
        """
        INSERT INTO orders (id, pickup_code, sector, seat, items_json, total_kzt, payment_method, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            order_id,
            pickup_code,
            payload.sector.strip(),
            payload.seat.strip(),
            json.dumps(resolved_items, ensure_ascii=False),
            total_kzt,
            payload.payment_method,
            "new",
            now,
            now,
        ),
    )
    conn.execute(
        """
        INSERT INTO audit_logs (order_id, action, actor, details, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            order_id,
            "ORDER_CREATED",
            "guest_checkout",
            f"Code #{pickup_code}, Total {total_kzt} KZT via {payload.payment_method}",
            now,
        ),
    )
    conn.commit()
    conn.close()

    return {
        "id": order_id,
        "pickup_code": pickup_code,
        "sector": payload.sector.strip(),
        "seat": payload.seat.strip(),
        "items": resolved_items,
        "total_kzt": total_kzt,
        "payment_method": payload.payment_method,
        "status": "new",
        "created_at": now,
    }


@app.patch("/api/orders/{order_id}/status")
def update_order_status(order_id: str, payload: OrderStatusUpdateRequest) -> Dict[str, Any]:
    if payload.status not in ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status: {payload.status}")

    conn = get_sqlite_conn()
    existing = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not existing:
        conn.close()
        raise HTTPException(status_code=404, detail="Order not found")

    # ADR-001 / LZ-9: Enforce Kanban WIP limit on 'in_progress' column
    if payload.status == "in_progress" and existing["status"] != "in_progress":
        active_count = conn.execute(
            "SELECT COUNT(*) AS cnt FROM orders WHERE status = 'in_progress'"
        ).fetchone()["cnt"]
        if active_count >= WIP_LIMIT:
            conn.close()
            raise HTTPException(
                status_code=409,
                detail=f"WIP limit exceeded: max {WIP_LIMIT} orders allowed in progress simultaneously",
            )

    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "UPDATE orders SET status = ?, updated_at = ? WHERE id = ?",
        (payload.status, now, order_id),
    )
    conn.execute(
        """
        INSERT INTO audit_logs (order_id, action, actor, details, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            order_id,
            "STATUS_CHANGED",
            payload.actor,
            f"{existing['status']} -> {payload.status}",
            now,
        ),
    )
    conn.commit()
    updated = dict(conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone())
    conn.close()
    updated["items"] = json.loads(updated.pop("items_json"))
    return updated


@app.get("/api/reviews")
def list_reviews() -> List[Dict[str, Any]]:
    conn = get_sqlite_conn()
    rows = conn.execute("SELECT * FROM reviews ORDER BY created_at DESC").fetchall()
    conn.close()
    return [
        {
            "id": r["id"],
            "order_code": r["order_code"],
            "redacted_text": r["redacted_text"],
            "pii_masked": bool(r["pii_masked"]),
            "ai_category": r["ai_category"],
            "confidence": r["confidence"],
            "created_at": r["created_at"],
        }
        for r in rows
    ]


@app.post("/api/reviews", status_code=201)
def create_review(payload: ReviewCreateRequest) -> Dict[str, Any]:
    redacted_text, pii_masked = scrub_pii(payload.text)
    category, confidence = classify_review_ai(redacted_text)
    review_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    conn = get_sqlite_conn()
    conn.execute(
        """
        INSERT INTO reviews (id, order_code, redacted_text, pii_masked, ai_category, confidence, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            review_id,
            payload.order_code,
            redacted_text,
            1 if pii_masked else 0,
            category,
            confidence,
            now,
        ),
    )
    conn.commit()
    conn.close()

    return {
        "id": review_id,
        "order_code": payload.order_code,
        "redacted_text": redacted_text,
        "pii_masked": pii_masked,
        "ai_category": category,
        "confidence": confidence,
        "created_at": now,
    }


def _build_z_report() -> Dict[str, Any]:
    """Release 2 (Variant B): Shift Z-report & manager summary for POS reconciliation."""
    conn = get_sqlite_conn()
    order_rows = conn.execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()
    review_rows = conn.execute("SELECT ai_category FROM reviews").fetchall()
    conn.close()

    total_orders = len(order_rows)
    completed_orders = 0
    active_orders = 0
    cancelled_orders = 0
    gross_revenue_kzt = 0
    payment_breakdown: Dict[str, int] = defaultdict(int)
    items_map: Dict[str, Dict[str, Any]] = {}

    for row in order_rows:
        status = row["status"]
        if status == "cancelled":
            cancelled_orders += 1
            continue
        if status == "completed":
            completed_orders += 1
        else:
            active_orders += 1
        gross_revenue_kzt += int(row["total_kzt"])
        payment_breakdown[row["payment_method"]] += int(row["total_kzt"])
        for entry in json.loads(row["items_json"]):
            name = entry["name"]
            if name not in items_map:
                items_map[name] = {"name": name, "quantity": 0, "revenue_kzt": 0}
            items_map[name]["quantity"] += int(entry["quantity"])
            items_map[name]["revenue_kzt"] += int(entry["subtotal_kzt"])

    reviews_summary: Dict[str, int] = defaultdict(int)
    for r in review_rows:
        reviews_summary[r["ai_category"]] += 1

    items_sold = sorted(items_map.values(), key=lambda x: x["quantity"], reverse=True)
    return {
        "shift_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "pos_sync_mode": "variant_b_z_report_csv",
        "total_orders": total_orders,
        "completed_orders": completed_orders,
        "active_orders": active_orders,
        "cancelled_orders": cancelled_orders,
        "gross_revenue_kzt": gross_revenue_kzt,
        "payment_breakdown": dict(payment_breakdown),
        "items_sold": items_sold,
        "reviews_summary": dict(reviews_summary),
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/reports/z-report")
def get_z_report(format: str = "json") -> Any:
    report = _build_z_report()
    if format.lower() == "csv":
        lines = [
            "metric,value",
            f"shift_date,{report['shift_date']}",
            f"total_orders,{report['total_orders']}",
            f"completed_orders,{report['completed_orders']}",
            f"active_orders,{report['active_orders']}",
            f"cancelled_orders,{report['cancelled_orders']}",
            f"gross_revenue_kzt,{report['gross_revenue_kzt']}",
            "",
            "item_name,quantity,revenue_kzt",
        ]
        for item in report["items_sold"]:
            safe_name = str(item["name"]).replace('"', '""')
            lines.append(f'"{safe_name}",{item["quantity"]},{item["revenue_kzt"]}')
        csv_body = "\ufeff" + "\n".join(lines) + "\n"
        return Response(
            content=csv_body.encode("utf-8"),
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="express_z_report_{report["shift_date"]}.csv"'
            },
        )
    return report


@app.post("/api/pos/sync")
def sync_pos_reconciliation() -> Dict[str, Any]:
    """Release 2 (Variant B): Record end-of-shift Z-report POS reconciliation in audit log."""
    report = _build_z_report()
    batch_id = f"Z-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{random.randint(100, 999)}"
    now = datetime.now(timezone.utc).isoformat()
    conn = get_sqlite_conn()
    conn.execute(
        """
        INSERT INTO audit_logs (order_id, action, actor, details, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            batch_id,
            "POS_Z_RECONCILIATION",
            "seller_pos_reconcile",
            f"Z-сверка {batch_id}: {report['total_orders'] - report['cancelled_orders']} заказов на {report['gross_revenue_kzt']} KZT",
            now,
        ),
    )
    conn.commit()
    conn.close()
    return {
        "synced": True,
        "batch_id": batch_id,
        "orders_count": report["total_orders"] - report["cancelled_orders"],
        "total_kzt": report["gross_revenue_kzt"],
        "synced_at": now,
    }


FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

    @app.get("/")
    def serve_index() -> FileResponse:
        return FileResponse(str(FRONTEND_DIR / "index.html"))

    @app.get("/seller")
    @app.get("/seller.html")
    def serve_seller() -> FileResponse:
        return FileResponse(str(FRONTEND_DIR / "seller.html"))

