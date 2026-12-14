# MurasAI ENGP — Приоритизированный backlog

- **P0** — критично: эксплуатируемая уязвимость, потеря данных или блокер всего остального. Делать первым, до новых функций.
- **P1** — нужно для пилота R1.
- **P2** — важно, после пилота или параллельно.
- **P3** — улучшения, исследования.

Репозитории: **FE** = `MurasAI`, **BE** = `Muras_Server`. Ссылки на находки — [AUDIT.md](AUDIT.md).

> Все задачи P0 меняют код. По брифу (§24) массовые изменения начинаются только после согласования плана. Задачи P0-01…P0-08 небольшие и точечные — рекомендуется согласовать их сразу, отдельно от остального плана.

## P0 — немедленно

| ID | Репо | Задача | Находка | Приёмка |
|---|---|---|---|---|
| P0-01 | BE | CORS: убрать `https://*.vercel.app`, только точные production-origin'ы из env (`CORS_ORIGINS`) | SEC-01 | Тест: чужой `*.vercel.app` не получает `Access-Control-Allow-Origin` |
| P0-02 | BE | `DemoDataSeeder` только при профиле `demo`; README без пароля | SEC-02 | Тест: в профиле по умолчанию пользователь не создаётся |
| P0-03 | BE | **Требует подтверждения владельца:** удалить/заблокировать демо-аккаунт в развёрнутой БД | SEC-02 | Вход `student@muras.ai` невозможен в production |
| P0-04 | BE | Rate limiting входа (по IP и email, Bucket4j in-memory сейчас → Redis в Phase 1) | SEC-03 | 6-я попытка за 15 мин → 429 |
| P0-05 | BE+FE | Включить CSRF (`CookieCsrfTokenRepository`), frontend шлёт `X-XSRF-TOKEN` | SEC-04 | Тест ST-10 |
| P0-06 | BE | Чат: только `role=user` от клиента, ≤ 4 000 символов, ≤ 20 сообщений, таймауты RestClient (3 с / 60 с), лимит 30 запросов/день на пользователя | SEC-05, ARC-08 | Тесты: `system` → 422, 2 МБ → 413/422, таймаут не блокирует |
| P0-07 | BE | Ротация session ID при входе; `401` + Problem Details при неудаче; dummy BCrypt для несуществующих email; `AuthenticationEntryPoint` → 401 | SEC-08…SEC-11 | ST-09, ST-22 |
| P0-08 | FE | Обновить `next` до исправленной версии, `npm audit fix` (без `--force`), удалить неиспользуемые зависимости | SEC-17, SEC-18 | `npm audit --omit=dev` без critical/high (или задокументированные исключения) |
| P0-09 | FE | Убрать `ui-avatars.com` → локальные инициалы | SEC-14 | Нет запросов к сторонним доменам (Playwright) |
| P0-10 | FE | Удалить `/api/generate-tests` (случайные оценки, без аутентификации) | SEC-19, MOCK-03 | Маршрут отсутствует |
| P0-11 | BE | Убрать запасные учётные данные БД; приложение не стартует без `DB_PASSWORD` в профиле `prod` | SEC-13 | Старт без env → понятная ошибка |
| P0-12 | BE+FE | CI: сборка, тесты (Testcontainers), lint, tsc, audit, gitleaks для обоих репозиториев | QA-01 | PR проверяются автоматически |

## P1 — для пилота R1

| ID | Репо | Задача | Находка / ADR |
|---|---|---|---|
| P1-01 | BE | Docker Compose (postgres, redis, затем keycloak, minio, mailpit); удалить сломанный H2-профиль | DB-05, DB-06, ADR-0009 |
| P1-02 | BE | Spring Modulith, структура модулей, пакет `legacy`, verify в CI | ADR-0001, ARC-11 |
| P1-03 | BE | Problem Details, correlation ID, `/api/v1`, springdoc OpenAPI | SEC-12, ADR-0007 |
| P1-04 | BE | Actuator (health/readiness/prometheus), JSON-логи без ПДн | INFRASTRUCTURE §4 |
| P1-05 | BE | Spring Session Redis, idle/absolute timeout | SEC-06 |
| P1-06 | BE | Dockerfile: JRE, non-root, healthcheck, `.dockerignore`, Java 21 | SEC-16 |
| P1-07 | BE | Отключить `baseline-on-migrate`; миграция V2 `users` (аддитивно) + уникальность `lower(email)` | SEC-20, DB-02, ADR-0010 |
| P1-08 | FE | Исправить tsc (декларации), lint-ошибки; удалить мёртвый код | QA-02…QA-04 |
| P1-09 | FE | Typed API client (openapi-typescript) + TanStack Query + обработка 401/403/409/422/429/5xx | ARC-07 |
| P1-10 | FE | Починить AI-чат: вызывать backend `/api/chat` (до NOVA) | MOCK-01 |
| P1-11 | FE | Убрать захардкоженные показатели: до появления реальных данных показывать честные пустые состояния (или явно помеченный демо-режим для презентаций) | MOCK-02, MOCK-07 |
| P1-12 | BE | Удалить фиктивный `POST /api/tests/generate` или вернуть 501 | MOCK-03 |
| P1-13 | FE | Inter с кириллицей; `kg` → `ky` с миграцией сохранённого значения; next-intl | ARC-04, ARC-05 |
| P1-14 | FE | Одна проверка сессии (серверный layout), `middleware.ts` → `proxy.ts` | ARC-02, ARC-06 |
| P1-15 | BE+FE+infra | Один origin через ATLAS (nginx в Compose; rewrites в `next dev`); `SameSite=Lax`; CORS off | ARC-01, ADR-0004 |
| P1-16 | BE | Outbox (Event Publication Registry) | ADR-0005 |
| P1-17 | BE+infra | Keycloak, BFF-вход, MFA, приглашения, Security Center | ADR-0002 |
| P1-18 | BE | organizations / access / people, memberships, роли, переключение контекста | ADR-0003 |
| P1-19 | BE | `tenant_id`, составные FK, RLS, роли БД, фреймворк cross-tenant тестов | ADR-0003 |
| P1-20 | FE | Дизайн-токены, примитивы, AppShell, состояния, axe/Lighthouse CI | DESIGN_SYSTEM |
| P1-21 | FE | Рабочие пространства Student / Teacher / Institution (каркас + серверная проверка) | ADR-0008 |
| P1-22 | BE+FE | Muras Campus R1 (CA-1…CA-4) + синтетический генератор данных | PRD §5.2 |
| P1-23 | BE+FE | Muras Journal R1 (JR-1…JR-8), GradebookGrid | PRD §5.3 |
| P1-24 | BE+FE | Расписание (SC-1, SC-2), объявления (AN-1) | PRD §5.4–5.5 |
| P1-25 | BE | NOVA минимум (AI-1, AI-2): квоты, streaming, история на сервере, circuit breaker | ADR-0006 |
| P1-26 | infra | Pilot-окружение, бэкапы с PITR, мониторинг/алерты, runbooks, CI/CD с откатом | INFRASTRUCTURE |
| P1-27 | all | Pentest/DAST, k6-профили утреннего входа и журнала | Phase 11 |
| P1-28 | product | Юридическая проверка: хостинг, договоры, DPA с AI/email-провайдерами | DATA_GOVERNANCE |
| P1-29 | product | Коммерческие предложения хостинга в КР → заполнить стоимость в PERFORMANCE §3 | PERFORMANCE |

## P2 — после пилота / параллельно

| ID | Задача |
|---|---|
| P2-01 | Passkeys/WebAuthn, recovery codes UX, step-up во всех высокорисковых операциях |
| P2-02 | Parent Workspace полностью, верификация guardianship, переключение детей |
| P2-03 | Muras Exam: банк вопросов, версии, попытки, идемпотентная сдача, разбор |
| P2-04 | Домашние задания и сдача работ (VAULT, антивирус) |
| P2-05 | Muras Documents: шаблоны, PDF, версии, согласования |
| P2-06 | Muras Connect: модерация, правила для несовершеннолетних, жалобы |
| P2-07 | Command palette, массовые операции, клавиатурные сценарии для администрации |
| P2-08 | Аналитика учреждения, асинхронные отчёты, read replica |
| P2-09 | Break-glass доступ с двойным утверждением |
| P2-10 | Экспорт данных субъекта, задачи сроков хранения (governance) |
| P2-11 | Redis-кеш расписания/справочников с защитой от stampede |
| P2-12 | Lighthouse RUM в production, дашборды Web Vitals |

## P3 — исследования и улучшения

| ID | Задача |
|---|---|
| P3-01 | Government Workspace и агрегаты по региону (после официального согласования) |
| P3-02 | Интеграционные контракты ИСУО/Түндүк — только после получения официального доступа и документации |
| P3-03 | University: кредиты, GPA, кафедры, сессии |
| P3-04 | TITAN (ClickHouse) — при подтверждённой нагрузке аналитики |
| P3-05 | Выделение NOVA в отдельный сервис — по метрикам |
| P3-06 | Локальная/суверенная LLM для сценариев с ПДн |
| P3-07 | PWA/офлайн-режим журнала |
| P3-08 | Партиционирование `audit_events`, `attendance_records` — по метрикам |
