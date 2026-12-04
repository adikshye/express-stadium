# Express — Веб-система предзаказа еды на стадионе без очередей

Сквозной учебно-практический и продуктовый проект **«Express»** (`express-stadium`) по всем 15 лабораторным работам (**ЛЗ 1–15**): веб-приложение формата **Self-Pickup** для предзаказа еды и напитков на фуд-корте стадиона с оплатой через **Kaspi QR**, получением **5-значного кода выдачи** без очередей, **Kanban-доской кухни (`WIP Limit: 3`)** и **локальным ИИ-классификатором отзывов (`Qwen2.5 7B Q4`, `0 ₸` доплаты, `EXP-28`)**.

- **Автор / Project Manager:** Шаяхметов Әділ, группа **АЖ-41**
- **Команда:** Әділ (PM), Динара (Frontend), Санжар (Backend / DevOps), Әлихан (QA)
- **Ключевой эффект:** решение проблемы 15-минутного перерыва (очереди 12–18 мин, 35% потерь спроса) при **3-летнем TCO = 336 000 ₸** (в **5,3 раза дешевле** AWS 1 800 000 ₸) и факте годового бюджета **78 000 / 112 000 ₸**.

---

## Что здесь смотреть за 5 минут

Быстрый маршрут для защиты проекта и технического собеседования:

1. **Живой код MVP (Frontend + Backend + Docker):**
   - Клиент и аналитический хаб (React + TypeScript): [`src/App.tsx`](src/App.tsx) и [`server.ts`](server.ts)
   - Облегчённая автономная витрина и доска продавца: [`frontend/index.html`](frontend/index.html) и [`frontend/seller.html`](frontend/seller.html)
   - FastAPI REST API (SQLite/PostgreSQL fallback, `UUIDv4`, `WIP=3`, аудит, `EXP-28` ПДн): [`backend/main.py`](backend/main.py)
2. **Итоги «Прогноз vs Факт» и 8 извлечённых уроков (ЛЗ 15):** [`docs/lessons-learned.md`](docs/lessons-learned.md)
3. **Executive Project Dashboard (ЛЗ 14):** [`docs/project_dashboard.png`](docs/project_dashboard.png) *(31/34 задач, 78 000 / 112 000 ₸, Cycle Time 2.1 дн., Throughput 7)*
4. **DORA Metrics Dashboard (ЛЗ 10):** [`docs/dora_dashboard.png`](docs/dora_dashboard.png) *(CFR: 7%, MTTR: 40 мин / 0.67 ч)*
5. **Оценка ИИ-классификатора (ЛЗ 12):** [`evals/dataset.jsonl`](evals/dataset.jsonl) *(36 примеров, Baseline 64% / F1 0,58 → Few-shot + отказ 86% / F1 0,85)* и [`docs/ai/ai-feature-card.md`](docs/ai/ai-feature-card.md)
6. **CI/CD и автотесты безопасности (ЛЗ 10):** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) *(`pytest` + сканер `Trivy`)*

---

## Полное оглавление портфолио (15 артефактов ЛЗ 1–15)

| ЛЗ | Тема / Артефакт | Ключевые факты и цифры | Файл в репозитории |
| :-: | :--- | :--- | :--- |
| **ЛЗ 1** | Устав проекта и бизнес-кейс | Перерыв 15 мин, очереди 12–18 мин, уход 35%; TCO 336 тыс ₸ vs AWS 1,8 млн ₸; 2,25 ₸/заказ; BEP 15 зак./мес | [`docs/charter.md`](docs/charter.md) |
| **ЛЗ 2** | Архитектурные решения (4 MADR) | Гибрид+Kanban (`WIP 3/2`) & Self-Pickup; FastAPI+PG/SQLite+Docker; VPS FinOps (5,3×); `Qwen2.5 7B Q4` (`F1=0,85`) | [`ADR-001`](docs/adr/ADR-001-delivery-model.md) · [`ADR-002`](docs/adr/ADR-002-tech-stack.md) · [`ADR-003`](docs/adr/ADR-003-vps-finops.md) · [`ADR-004`](docs/adr/ADR-004-ai-feature.md) |
| **ЛЗ 3** | Стейкхолдеры, коммуникации и Story Map | Матрица Власть/Интерес, скрытый стейкхолдер старой POS-кассы (`R-04`), план коммуникаций | [`docs/requirements/stakeholders.md`](docs/requirements/stakeholders.md) · [`storymap.png`](docs/requirements/storymap.png) |
| **ЛЗ 4** | Нефункциональные требования (12 NFR) | SLO 99,9%, p99 < 1 с на `/api/menu`, маскирование ПДн, `UUIDv4`, Rate Limit 5 req/min, `localStorage`, `390×844` | [`docs/nfr.md`](docs/nfr.md) |
| **ЛЗ 5** | WBS по 3 инкрементам, RACI и зависимости | 3 инкремента, RACI (Әділ/Динара/Санжар/Әлихан), 5 зависимостей, Capacity 204 ч (факт 197 ч) | [`docs/plan/wbs-and-releases.md`](docs/plan/wbs-and-releases.md) · [`wbs.md`](docs/plan/wbs.md) · [`dependencies.md`](docs/plan/dependencies.md) |
| **ЛЗ 6** | Прогноз Монте-Карло и RAID-журнал | 10 000 прогонов (`P50 = 9 нед.`, `P85 = 11 нед.` → 14 дек.); риск `R-04` и резерв 29/36 ч | [`monte_carlo.py`](docs/simulation/monte_carlo.py) · [`histogram.png`](docs/simulation/monte_carlo_histogram.png) · [`raid-log.md`](docs/security/raid-log.md) |
| **ЛЗ 7** | Модель угроз STRIDE и безопасность | 6 категорий угроз (`Spoofing`, `Tampering`, `Repudiation`, `IDOR`, `DoS`, `EoP`), задачи `EXP-18`..`EXP-20` | [`docs/security/threat-model.json`](docs/security/threat-model.json) |
| **ЛЗ 8** | Scope of Work, SLA/SLO и FinOps | Границы MVP, SLA/SLO 99,9%, годовой бюджет план 112 000 ₸ / факт 78 000 ₸ | [`docs/sow.md`](docs/sow.md) |
| **ЛЗ 9** | Kanban-доска, WIP-лимиты, DoR и DoD | `WIP: 3` в коде и процессе, шаблон User Story и скрипт синхронизации GitHub Issues | [`frontend/seller.html`](frontend/seller.html) · [`story.md`](.github/ISSUE_TEMPLATE/story.md) · [`sync_github_issues.sh`](scripts/sync_github_issues.sh) |
| **ЛЗ 10** | CI/CD, автотесты и DORA-метрики | GitHub Actions (`pytest` + `Trivy`), `CFR: 7%`, `MTTR: 40 мин`, Lead Time 2.1 дня | [`.github/workflows/ci.yml`](.github/workflows/ci.yml) · [`backend/test_main.py`](backend/test_main.py) · [`dora_dashboard.png`](docs/dora_dashboard.png) |
| **ЛЗ 11** | UAT, Blameless Postmortem и Runbook | UAT 10 сценариев (8 сразу + `BUG-01`/вёрстка = 10/10); Postmortem `502` (13 мин, `EXP-25`..`27`); Runbook | [`docs/qa/uat-and-postmortem.md`](docs/qa/uat-and-postmortem.md) · [`docs/ops/runbook.md`](docs/ops/runbook.md) |
| **ЛЗ 12** | ИИ-классификатор, Evals и AI Feature Card | 36 примеров (16/8/7/5, 6 сложных), скрипт `evals/run.py` (64% / F1 0,58), 4 подхода, 10 рисков, 0 ₸ CPU | [`evals/dataset.jsonl`](evals/dataset.jsonl) · [`evals/run.py`](evals/run.py) · [`baseline_results.json`](evals/raw/baseline_results.json) · [`ai-feature-card.md`](docs/ai/ai-feature-card.md) |
| **ЛЗ 13** | ИИ PM-ассистент и журнал верификации | Еженедельный статус-отчёт (`Done: 8`, `In Progress: 2`, `Review: 1`, `To Do: 4`, `Backlog: 1`, `Cancelled: 2`), 0 ПДн | [`pm_ai_assistant.py`](scripts/pm_ai_assistant.py) · [`latest_ai_status_report.md`](docs/latest_ai_status_report.md) · [`verification-log.md`](docs/verification-log.md) |
| **ЛЗ 14** | WSJF (10 инициатив), статус и ADKAR | Топ-3 WSJF (12,0 / 7,0 / 5,3; WIP=3), статус YELLOW, Вариант B (0 ₸), диалог, 8-нед. план, дашборд | [`docs/portfolio/wsjf-and-status.md`](docs/portfolio/wsjf-and-status.md) · [`docs/project_dashboard.png`](docs/project_dashboard.png) |
| **ЛЗ 15** | Итоговая сдача MVP и Lessons Learned | Таблица «Прогноз vs Факт» (11 метрик) и 8 уроков; готовый продукт в Docker/FastAPI/React | [`docs/lessons-learned.md`](docs/lessons-learned.md) · [`backend/main.py`](backend/main.py) · [`docker-compose.yml`](docker-compose.yml) |

---

## 3 способа запуска MVP

### 1. React / Vite Full-Stack Preview (Node.js, порт `3000`)
Запускает полноценную витрину болельщика, Kanban-доску продавца (`WIP: 3`), форму отзывов с очисткой ПДн (`EXP-28`) и вкладку проектных артефактов (дашборды, STRIDE, Evals, Issues):
```bash
npm install
npm run dev
```
Откройте в браузере: `http://localhost:3000/`

### 2. Python FastAPI Backend + SQLite Fallback (порт `8000`)
Запускает продакшн-совместимый REST API и встроенные статические страницы из `frontend/` с автоматическим переключением на SQLite при отсутствии PostgreSQL:
```bash
python -m pip install -r backend/requirements.txt
cd backend
python -m uvicorn main:app --port 8000
```
После запуска доступны:
- Витрина клиента: `http://localhost:8000/`
- Kanban-доска продавца: `http://localhost:8000/seller.html`
- Healthcheck: `http://localhost:8000/api/health`
- Swagger OpenAPI: `http://localhost:8000/docs`

### 3. Docker Compose (PostgreSQL 15 + FastAPI)
Поднимает базу данных PostgreSQL 15 с `healthcheck`, инициализацией схемы [`db/init.sql`](db/init.sql) и бэкенд-сервисом:
```bash
docker compose up --build
```

### Локальный прогон автотестов и оценок ИИ
```bash
# Модульные и интеграционные тесты FastAPI (UUIDv4, WIP=3, EXP-28, цены)
cd backend && python -m pytest test_main.py -v

# Воспроизводимая оценка Baseline Regex на 36 отзывах
python evals/run.py

# Генерация ИИ статус-отчёта и дашбордов
python scripts/pm_ai_assistant.py
python scripts/generate_dashboards.py
```

---

## Правила готовности и завершенности (ЛЗ 9)

- **DoR (Definition of Ready):** Задача чётко сформулирована по шаблону User Story, оценена в Story Points / часах, привязана к релизу (Инкремент 1–3), проверены зависимости и указаны проверяемые критерии приёмки в формате `Given-When-Then`.
- **DoD (Definition of Done):** Код написан и отформатирован, покрыт автотестами (`python -m pytest`), прошёл проверку мобильной адаптивности (`390×844`) и безопасности (`Trivy`, отсутствие ПДн), прошёл Code Review (`Review/QA WIP: 2`) и влит в ветку `main`.
