# MurasAI ENGP — Стратегия тестирования

Правило: **не утверждать, что проверка прошла, если она не запускалась.** В PROGRESS.md для каждой фазы фиксируется, какие проверки запускались и с каким результатом.

## 1. Текущее состояние (Phase 0, проверено)

| Проверка | Результат |
|---|---|
| `mvn package -DskipTests` | ✅ |
| `mvn test` | ❌ `contextLoads` требует PostgreSQL на `localhost:5432` |
| Запуск backend с профилем `dev` (H2) | ❌ `Unknown data type: "TIMESTAMPTZ"` |
| Запуск backend на PostgreSQL 16 | ✅ (временная локальная БД аудита) |
| `next build` | ✅ |
| `tsc --noEmit` | ❌ 1 ошибка (`Sidebar.tsx:7`) |
| `eslint` | ❌ 3 ошибки, 2 предупреждения |
| `npm audit --omit=dev` | ❌ 13 уязвимостей (1 critical, 8 high) |
| Unit / integration / E2E тесты | Отсутствуют |
| CI | Отсутствует |

## 2. Пирамида и инструменты

| Уровень | Backend | Frontend |
|---|---|---|
| Unit | JUnit 5, AssertJ; доменная логика без Spring | Vitest + Testing Library |
| Модульные границы | Spring Modulith `ApplicationModules.verify()`, `@ApplicationModuleTest`; ArchUnit | ESLint `import/no-restricted-paths` между features |
| Интеграционные | `@SpringBootTest` + **Testcontainers** (PostgreSQL 16, Redis 7) — без H2 | MSW для API |
| Security | `spring-security-test`: `@WithMockUser` недостаточно — фабрика `MurasPrincipal` с membership/ролью/tenant | — |
| Контракты | OpenAPI snapshot + openapi-diff; RestAssured | `openapi-typescript` + `tsc` |
| E2E | — | Playwright (Chromium + WebKit mobile), против Compose-стенда |
| Доступность | — | `@axe-core/playwright` на каждой странице, ручная проверка с NVDA/VoiceOver перед релизом |
| Производительность | k6 (PERFORMANCE.md §4); счётчик SQL на эндпоинт | Lighthouse CI, size-limit |
| Безопасность | SAST (CodeQL/Semgrep), Dependency-Check, gitleaks, Trivy; DAST — OWASP ZAP baseline по staging | `npm audit`, eslint-plugin-security |

## 3. Обязательные тесты безопасности и изоляции

Каждый пункт — автоматический тест, который должен существовать до релиза соответствующей функции.

| # | Сценарий | Ожидание |
|---|---|---|
| ST-01 | Пользователь tenant A запрашивает любой ресурс tenant B по UUID (параметризованный тест по **всем** эндпоинтам `/api/v1` с path-параметрами) | 404, данные не раскрыты |
| ST-02 | Учащийся запрашивает оценки другого учащегося своей группы | 404 |
| ST-03 | Родитель запрашивает данные ребёнка без `VERIFIED` guardianship | 404 |
| ST-04 | Учитель меняет оценку в группе/предмете без назначения | 403/404 |
| ST-05 | Учитель меняет оценку после закрытия периода | 409/403 |
| ST-06 | INSTITUTION_ADMIN выдаёт себе или другому роль выше своей / роль в другом tenant | 403, аудит |
| ST-07 | Доступ к привилегированной операции без MFA / с устаревшим `auth_time` | step-up required |
| ST-08 | Повтор старого session cookie после logout / после отзыва сессии | 401 |
| ST-09 | Session ID меняется после входа и после смены активного membership | Да |
| ST-10 | Изменяющий запрос без CSRF-токена или с чужим `Origin` | 403 |
| ST-11 | XSS-полезные нагрузки в именах, объявлениях, ответах AI отображаются как текст | Нет исполнения (Playwright) |
| ST-12 | SQL-инъекции в фильтрах/сортировке | 400/422, без ошибок SQL |
| ST-13 | Кеш: два пользователя разных tenants/ролей запрашивают один маршрут | Ответы различаются корректно, ключи содержат tenant/user |
| ST-14 | Поиск не возвращает документы вне прав | Да |
| ST-15 | AI: RAG не включает материалы, недоступные пользователю; клиентская `system`-роль отклоняется; превышение квоты → 429 | Да |
| ST-16 | Конкурентное выставление оценки двумя учителями (две транзакции с одной `version`) | Одна успешна, вторая 409, история корректна |
| ST-17 | Повторная сдача попытки теста (тот же `Idempotency-Key`; разные ключи после SUBMITTED) | Один результат; второй — 409 |
| ST-18 | Правильные ответы не присутствуют в ответах API до SUBMITTED | Да (проверка JSON) |
| ST-19 | Сбой после COMMIT до отправки события (kill воркера) | Событие доставлено после рестарта (outbox) |
| ST-20 | Недоступность AI/Redis-кеша/S3 | Журнал и расписание работают |
| ST-21 | Логи не содержат паролей, токенов, cookie, значений оценок | Тест на appender |
| ST-22 | Rate limit входа и перечисление аккаунтов (одинаковый ответ и сравнимое время) | Да |

## 4. Тестовые данные

Только синтетические (DATA_GOVERNANCE.md §7). Фабрики: `TestTenants`, `TestPeople` (Java), фикстуры Playwright, генератор объёмных данных для k6 и `EXPLAIN ANALYZE`.

## 5. Критерии качества в CI (минимум с Phase 1)

- Все тесты зелёные; покрытие строк доменных модулей ≥ 70 % (цель, не самоцель; критичные модули `access`, `journal`, `assessment` — ≥ 85 % веток).
- Нет новых уязвимостей high/critical.
- Lint и `tsc` без ошибок.
- Нет ломающих изменений OpenAPI без новой версии.
- Bundle budget не превышен.
- axe: 0 нарушений уровня serious/critical.
