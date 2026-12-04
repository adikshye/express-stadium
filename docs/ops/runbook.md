# Инструкция эксплуатации и аварийного восстановления (Runbook) — «Express» (ЛЗ 11)

- **Проект:** Express (`express-stadium`)
- **Ответственные за эксплуатацию:** Санжар (Backend/DevOps), Шаяхметов Әділ (PM / дежурный координатор)
- **Целевой SLO:** **99,9%** | **Фактический MTTR после внедрения Runbook:** **40 мин (0,67 ч)**
- **Связанные артефакты:** [`docker-compose.yml`](../../docker-compose.yml), [`backend/main.py`](../../backend/main.py), [ADR-002](../adr/ADR-002-tech-stack.md), [ADR-004](../adr/ADR-004-ai-feature.md)

---

## 1. Проверка работоспособности сервиса (`/api/health`)

Перед началом каждого матча (за 2 часа до стартового свистка) и после любых обновлений проверьте состояние API и БД:

```bash
curl -s http://localhost:8000/api/health
```

**Ожидаемый эталонный ответ (`HTTP 200 OK`):**
```json
{
  "status": "ok",
  "service": "express-stadium-backend",
  "database": "postgresql",
  "wip_limit": 3,
  "timestamp": "2026-12-05T12:00:00+00:00"
}
```
- Если `"database": "sqlite"` — PostgreSQL недоступен, и система автоматически перешла на резервный SQLite.
- Убедитесь в панели **Uptime Kuma** (`EXP-21`), что монитор `/api/health` зелёный, а потребление RAM < 80% (`EXP-27`).

---

## 2. Перезапуск и обновление Docker Compose

При деградации воркеров (`502 Bad Gateway`) или после деплоя выполните контролируемый перезапуск контейнеров:

```bash
# Проверка статуса контейнеров и логов
docker compose ps
docker compose logs --tail=100 backend db

# Мягкий перезапуск без пересборки
docker compose restart backend

# Полный перезапуск со сборкой и ожиданием healthcheck PostgreSQL
docker compose down
docker compose up -d --build
```
После старта проверьте `GET /api/health` и тестовое чтение меню `curl -s http://localhost:8000/api/menu`.

---

## 3. Резервное копирование и восстановление PostgreSQL

Ежедневный автоматический бэкап выполняется по `cron` (RPO ≤ 24 ч). Ручное резервное копирование перед матчем и восстановление при сбое выполняются следующими командами:

### Создание бэкапа (`pg_dump`)
```bash
mkdir -p backups
docker exec express_db pg_dump -U "${POSTGRES_USER:-express_user}" -d "${POSTGRES_DB:-express_stadium}" > "backups/express_$(date +%Y%m%d_%H%M).sql"
```

### Восстановление из бэкапа (`psql`)
```bash
# 1. Остановить backend, чтобы освободить активные сессии
docker compose stop backend

# 2. Восстановить дамп в базу
Get-Content backups/express_latest.sql | docker exec -i express_db psql -U express_user -d express_stadium
# (на Linux/macOS):
# docker exec -i express_db psql -U "${POSTGRES_USER:-express_user}" -d "${POSTGRES_DB:-express_stadium}" < backups/express_latest.sql

# 3. Запустить backend и проверить /api/health
docker compose start backend
```

---

## 4. Переключение на резервный SQLite / Offline-режим

Если основной инстанс PostgreSQL вышел из строя во время матча и восстановление занимает > 5 минут:

1. **Серверный fallback на SQLite:**
   - В `backend/main.py` функция `get_db_backend()` автоматически переключается на SQLite при недоступности `DATABASE_URL`.
   - Для принудительной фиксации локальной БД перезапустите API без переменной `DATABASE_URL`:
     ```bash
     cd backend
     python -m uvicorn main:app --host 0.0.0.0 --port 8000
     ```
   - На `/api/health` статус сменится на `"database": "sqlite"`, витрина, оформление заказов и Kanban-доска продолжат работу в файле `express_mvp.db`.

2. **Клиентский offline-режим (`localStorage`):**
   - При кратковременном пропадании Wi-Fi/4G в чаше стадиона выбранная корзина и история последних заказов болельщика сохраняются в браузере в `localStorage` (`express_stadium_offline_cart` / `express_stadium_cart_v2`).
   - При восстановлении сети клиент сразу завершает оплату Kaspi QR без повторного набора корзины.

---

## 5. Отключение ИИ-функции feature-флагом (ADR-004)

Если локальная модель `Qwen2.5 7B (Q4)` на CPU перегружает сервер в игровой день, либо доля ручных переназначений менеджером превысила **15%** (сейчас 11%), ИИ-классификатор отключается **без изменения кода и без остановки приёма заказов**:

1. Откройте `.env` или секцию `environment` для сервиса `backend` в `docker-compose.yml` и задайте флаг:
   ```env
   AI_CLASSIFIER_ENABLED=false
   ```
2. Примените конфигурацию:
   ```bash
   docker compose up -d backend
   ```
3. **Поведение при выключенном флаге:**
   - Приём отзывов (`POST /api/reviews`) и обязательная очистка ПДн (`EXP-28` — `scrub_pii()`) продолжают работать в штатном режиме.
   - Автоматическая LLM-маршрутизация отключается (отзывы сохраняются со статусом `manual_triage` / детерминированным фоллбэком до разбора менеджером или пересмотра модели).
4. После снижения нагрузки верните `AI_CLASSIFIER_ENABLED=true` и выполните `docker compose up -d backend`.
