# MurasAI ENGP — Roadmap

Работа по фазам; каждая фаза завершается работающим результатом и проверенными критериями приёмки. Оценки длительности — для команды 2–3 инженера, ориентировочные.

```mermaid
gantt
  dateFormat  YYYY-MM-DD
  title Путь к пилоту (ориентировочно)
  section Основа
  Phase 0 Аудит и архитектура     :done,   p0, 2026-12-14, 3d
  Phase 1 Foundation & Security    :        p1, after p0, 3w
  Phase 2 Muras ID & Multi-tenancy :        p2, after p1, 4w
  Phase 3 Design System & Workspaces :      p3, after p1, 4w
  section Продукт R1
  Phase 4 Muras Campus             :        p4, after p2, 3w
  Phase 5 Muras Journal            :        p5, after p4, 5w
  section Расширение
  Phase 6 Muras Exam               :        p6, after p5, 4w
  Phase 7 Muras Intelligence       :        p7, after p5, 3w
  Phase 8 Documents & Communication:        p8, after p6, 4w
  Phase 9 Analytics & Gov foundation:       p9, after p8, 4w
  section Запуск
  Phase 10 Production Infrastructure :      p10, after p5, 3w
  Phase 11 Security audit & Load     :      p11, after p10, 2w
  Phase 12 Pilot Deployment          :      p12, after p11, 2w
```

**Путь к пилоту R1 (один колледж):** Phases 0 → 1 → 2 (+3 параллельно) → 4 → 5 → 10 → 11 → 12. Phases 6–9 — после или параллельно пилоту. Phase 7 в минимальном виде (AI-1/AI-2 из PRD) может войти в R1.

---

## Phase 0 — Repository Audit & Product Architecture ✅ (этот этап)

Результат: CLAUDE.md, docs/*, ADR 0001–0010, backlog. Код не менялся.
Приёмка: владелец согласовал ADR, backlog P0 и рамки R1 (PRD §8 — ответы на открытые вопросы).

## Phase 1 — Core Foundation & Security

Цель: закрыть критические уязвимости и подготовить фундамент, не ломая текущие экраны.
- P0-исправления безопасности (BACKLOG: P0-01…P0-12).
- Docker Compose (postgres, redis), Testcontainers, CI для обоих репозиториев.
- Spring Modulith, пакеты модулей, `legacy`-пакет; Actuator + Prometheus; JSON-логи с correlation ID; Problem Details; `/api/v1` каркас; OpenAPI.
- Spring Session Redis; outbox (Event Publication Registry).
- Frontend: исправить tsc/lint, удалить мёртвый код и зависимости, typed API client, починить чат (вызов backend), убрать фиктивные числа или пометить демо-режим.
Приёмка: SEC-01…SEC-05 закрыты и покрыты тестами; CI зелёный; `docker compose up` поднимает стек; `ApplicationModules.verify()` проходит.

## Phase 2 — Muras ID & Multi-tenancy

- Keycloak в Compose, realm как код; BFF-вход (ADR-0002); MFA TOTP; приглашения; Security Center (сессии, события).
- Модули `organizations`, `access`, `people`: memberships, роли, разрешения, переключение контекста.
- `tenant_id`, составные FK, RLS на первых таблицах; cross-tenant тестовый фреймворк (ST-01).
Приёмка: ID-1…ID-6; ST-01, ST-06…ST-10, ST-22 зелёные.

## Phase 3 — Design System & Role-Based Workspaces

- Токены, типографика с кириллицей, примитивы, AppShell, command palette, состояния.
- `next-intl` (`ky`/`ru`/`en`), route groups рабочих пространств, серверный layout с одной загрузкой `/me`.
- Lighthouse CI, axe, bundle budget.
Приёмка: каталог компонентов; axe 0 serious; бюджет JS соблюдён; LCP ≤ 2,5 с на эталонном профиле (лабораторно).

## Phase 4 — Muras Campus

CA-1…CA-4. Синтетический генератор данных. Приёмка: по PRD.

## Phase 5 — Muras Journal (+ расписание, объявления)

JR-1…JR-8, SC-1…SC-2, AN-1. Приёмка: по PRD; ST-02, ST-04, ST-05, ST-16; k6 smoke для журнала.

## Phase 6 — Muras Exam

Банк вопросов, версии тестов, попытки, таймер, автосохранение, серверная проверка, разбор после сдачи. Приёмка: ST-17, ST-18; «массовая сдача» k6.

## Phase 7 — Muras Intelligence

NOVA (ADR-0006): провайдеры, квоты, streaming, история, circuit breaker; репетитор; черновики материалов для преподавателя; RAG по разрешённым материалам с проверкой прав. Приёмка: ST-15, ST-20; red-team набор prompt injection.

## Phase 8 — Documents & Communication

Шаблоны и PDF, версии, согласования (без имитации ЭЦП), объявления/сообщения с модерацией и правилами для несовершеннолетних, уведомления (MERCURY), VAULT. Приёмка: антивирус, presigned URLs, ST-14.

## Phase 9 — Analytics & Government Integration Foundation

Агрегаты учреждения, k-анонимность, асинхронные отчёты, read replica; контракты (порты) интеграций и mock-адаптеры только для dev/test. Приёмка: тест подавления малых групп; отчёты не влияют на латентность ядра.

## Phase 10 — Production Infrastructure

IaC, pilot-окружение, TLS, бэкапы с PITR, мониторинг и алерты по SLO, runbooks, CI/CD с откатом. Приёмка: учения по восстановлению с измеренными RPO/RTO.

## Phase 11 — Security Audit & Load Testing

Внутренний аудит по ASVS L2, DAST, внешний pentest, k6 (все профили) с отчётом. Приёмка: нет открытых critical/high; SLO на целевой нагрузке ×5.

## Phase 12 — Pilot Deployment

Онбординг колледжа: импорт данных, обучение, поддержка, мониторинг метрик пилота (PRODUCT_VISION §8). Приёмка: критерии PRD §6.

---

Детализированные задачи — [BACKLOG.md](BACKLOG.md). Текущее состояние — [PROGRESS.md](PROGRESS.md).
