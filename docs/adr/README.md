# Architecture Decision Records

Формат: контекст → варианты → решение → последствия. Статусы: `Proposed` (ждёт согласования), `Accepted`, `Superseded by ADR-XXXX`.

Все ADR ниже созданы в Phase 0 и имеют статус **Proposed**, пока владелец продукта их не согласует.

| № | Решение | Статус |
|---|---|---|
| [0001](0001-modular-monolith-spring-modulith.md) | Модульный монолит на Spring Modulith; микросервисы только по измеримой необходимости | Proposed |
| [0002](0002-muras-id-keycloak-bff.md) | Muras ID: Keycloak как IdP + BFF-сессия в Jupiter (Spring Session / Redis) | Proposed |
| [0003](0003-multi-tenancy-shared-schema-rls.md) | Мультиарендность: общая схема, `tenant_id`, составные FK, PostgreSQL RLS как второй уровень защиты | Proposed |
| [0004](0004-same-site-topology-csrf.md) | Один сайт за ATLAS (reverse proxy), без CORS; CSRF включён; cookie `SameSite=Lax` | Proposed |
| [0005](0005-background-processing-postgres-outbox.md) | MERCURY: transactional outbox и очередь задач на PostgreSQL; брокер — позже, по метрикам | Proposed |
| [0006](0006-nova-ai-gateway.md) | NOVA: изолированный AI-модуль с абстракцией провайдера, квотами и политикой данных | Proposed |
| [0007](0007-api-conventions.md) | REST `/api/v1`, Problem Details (RFC 9457), cursor-пагинация, Idempotency-Key, OpenAPI | Proposed |
| [0008](0008-frontend-architecture.md) | Одно Next.js-приложение с layout'ами рабочих пространств, TanStack Query, next-intl (`ky`/`ru`/`en`) | Proposed |
| [0009](0009-deployment-compose-first.md) | Docker Compose на VM для pilot; Kubernetes — только при доказанной необходимости | Proposed |
| [0010](0010-legacy-schema-coexistence.md) | Унаследованные таблицы не удаляются; новая доменная схема создаётся рядом | Proposed |
