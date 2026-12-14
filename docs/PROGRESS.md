# MurasAI ENGP — Состояние разработки

Этот файл позволяет новому сеансу продолжить работу без потери контекста. Обновляется в конце каждого этапа.

## Текущая фаза

**Phase 0 — Repository Audit & Product Architecture: завершена, ожидает согласования.**
Следующая: Phase 1 (начинать только после согласования; см. «Ожидает решения»).

## Журнал

### 2026-12-14 — Phase 0

**Сделано**
- Полный аудит обоих репозиториев → `docs/AUDIT.md` (находки SEC-*, MOCK-*, ARC-*, DB-*, QA-* с файлами и строками).
- Целевая архитектура, ADR 0001–0010 (все `Proposed`), документы: PRODUCT_VISION, PRD (Release 1 «Pilot College»), ARCHITECTURE (C4, sequence, deployment), DATABASE_DESIGN (ER, ограничения, миграции), SECURITY, THREAT_MODEL, DATA_GOVERNANCE, DESIGN_SYSTEM, PERFORMANCE (бюджеты, capacity planning, k6-профили), INFRASTRUCTURE (профили, SLO, RPO/RTO, runbooks), API, TESTING, ROADMAP, BACKLOG.
- `CLAUDE.md` в обоих репозиториях; `tools/capacity/cap.py` — воспроизводимая модель мощностей.

**Изменённые файлы**
- MurasAI: `CLAUDE.md`, `docs/**`, `tools/capacity/cap.py` (новые). Исходный код не менялся.
- Muras_Server: `CLAUDE.md`, `docs/README.md` (новые). Исходный код не менялся.

**Проверки, которые запускались (результаты)**
| Проверка | Результат |
|---|---|
| FE `npm ci` | ✅ |
| FE `npx tsc --noEmit` | ❌ `Sidebar.tsx:7` — нет декларации для `.jpg` |
| FE `npx eslint .` | ❌ 3 ошибки, 2 предупреждения |
| FE `next build` | ✅ (предупреждение: `middleware` → `proxy`) |
| FE `npm audit --omit=dev` | ❌ 13 уязвимостей: 1 critical (`next`), 8 high |
| BE `mvn package -DskipTests` | ✅ |
| BE `mvn test` | ❌ `contextLoads`: нет PostgreSQL |
| BE запуск `dev` (H2) | ❌ `TIMESTAMPTZ` не поддерживается H2 |
| BE запуск на временной PostgreSQL 16 + HTTP-пробы | ✅ запуск; подтверждены SEC-01, SEC-03, SEC-05, SEC-08, SEC-09, SEC-10, SEC-11, MOCK-03, MOCK-08 |

Временная локальная БД аудита создана только в контейнере сессии; внешние системы не затрагивались.

**Нерешённые проблемы** — все находки AUDIT.md открыты; план — BACKLOG.md.

## Ожидает решения владельца

1. Согласовать ADR 0001–0010 (особенно ADR-0002 Keycloak и ADR-0004 единый origin).
2. Разрешить точечные P0-исправления безопасности (BACKLOG P0-01…P0-12).
3. P0-03: есть ли развёрнутая production-БД и можно ли заблокировать демо-аккаунт.
4. Ответы на открытые вопросы PRD §8 (пилотный колледж, хостинг, AI-провайдер, родители в R1).

## Как продолжить (для нового сеанса)

1. Прочитать `CLAUDE.md` обоих репозиториев, затем этот файл, `BACKLOG.md`, нужные ADR.
2. Взять задачи текущей фазы по порядку приоритета.
3. Перед этапом: изучить код, зависимости, риски, короткий план. После этапа: сборка, тесты, tsc/lint, миграции, обновить docs, BACKLOG и этот файл (изменённые файлы, проверки, нерешённое).
