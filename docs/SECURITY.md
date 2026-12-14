# MurasAI ENGP — Безопасность

Целевой уровень: **OWASP ASVS 5.0 Level 2** для всей платформы; повышенные требования (элементы L3) — для `identity`, `access`, `journal`, `audit`, экспорта данных и административных функций. Ориентиры: OWASP Cheat Sheet Series, NIST SP 800-63B (аутентификаторы), OWASP API Security Top 10, OWASP Top 10 for LLM Applications.

Текущие уязвимости — [AUDIT.md §3.1](AUDIT.md). Модель угроз — [THREAT_MODEL.md](THREAT_MODEL.md).

---

## 1. Немедленные меры (P0, до любых новых функций)

| # | Мера | Закрывает |
|---|---|---|
| 1 | Заменить `https://*.vercel.app` на точный список origin'ов production; убрать wildcard из `allowedOriginPatterns` | SEC-01 |
| 2 | Запускать `DemoDataSeeder` только в профиле `demo`; удалить демо-аккаунт из production БД (после подтверждения владельца) и сменить пароль везде, где он мог использоваться | SEC-02 |
| 3 | Rate limit на `/api/auth/login`: по IP и по аккаунту (например, 5 попыток / 15 мин на аккаунт с прогрессивной задержкой, 20 / мин на IP) | SEC-03 |
| 4 | Включить CSRF (`CookieCsrfTokenRepository`), frontend передаёт `X-XSRF-TOKEN` | SEC-04 |
| 5 | Чат: принимать от клиента только `role=user`, ограничить длину и число сообщений, таймауты `RestClient`, лимит запросов на пользователя | SEC-05 |
| 6 | Ротация ID сессии при входе (`ChangeSessionIdAuthenticationStrategy`), `401` + Problem Details на неудачный вход, фиктивная проверка BCrypt для несуществующих email | SEC-08…SEC-11 |
| 7 | `npm audit fix` в пределах совместимых версий, обновление `next` до исправленной версии; удаление неиспользуемых пакетов | SEC-17, SEC-18 |
| 8 | Убрать `ui-avatars.com`: инициалы рендерить локально | SEC-14 |

Все P0-изменения требуют согласования (бриф §24) — список в [BACKLOG.md](BACKLOG.md).

---

## 2. Muras ID (аутентификация)

Архитектура — ADR-0002 (Keycloak + BFF-сессия).

| Требование | Реализация |
|---|---|
| Регистрация | Самостоятельная регистрация выключена. Аккаунт создаётся по **приглашению** учреждения (одноразовая ссылка, TTL 7 дней, привязана к email и membership) |
| Подтверждение email | Keycloak required action `VERIFY_EMAIL` |
| Хранение паролей | Argon2id (Keycloak), параметры по OWASP; BCrypt-хеши (если появятся) — перенос с перехешированием при входе |
| Политика паролей | Мин. 12 символов, без требований к составу (NIST 800-63B), blacklist распространённых паролей, запрет совпадения с email/именем |
| MFA | TOTP, WebAuthn/passkeys; recovery codes (10 одноразовых); обязательна для привилегированных ролей (ADR-0002) |
| Passkeys | WebAuthn с `userVerification=required` для привилегированных ролей |
| Восстановление | Ссылка на подтверждённый email, TTL 15 мин, одноразовая; после восстановления — инвалидация всех сессий; для привилегированных ролей — восстановление через администратора безопасности с проверкой личности |
| Защита от перебора | Keycloak brute-force detection + rate limit на ATLAS; ответы не различают «нет аккаунта» и «неверный пароль» (одинаковое время и текст) |
| Сессии | `__Host-` cookie, `HttpOnly; Secure; SameSite=Lax`; ротация ID при входе и повышении привилегий; idle 30 мин / absolute 12 ч (привилегированные: 15 мин / 8 ч) |
| Управление сессиями | Security Center: список активных сессий (устройство, примерное местоположение по стране, время), завершение отдельной сессии и всех остальных; back-channel logout из Keycloak |
| Step-up | Для операций высокого риска — `acr` MFA и `auth_time` ≤ 15 мин |
| Журнал | Вход, выход, неудачи, смена MFA/пароля, восстановление — в `audit_events` и в Security Center пользователя |

Запрещено: токены и идентификаторы сессии в `localStorage`/`sessionStorage`; собственная криптография; собственный OAuth/OIDC; выдача административной роли при регистрации.

---

## 3. Защита веб-слоя

| Контроль | Значение |
|---|---|
| CORS | Выключен (один origin, ADR-0004) |
| CSRF | Обязателен для `POST/PUT/PATCH/DELETE`; дополнительно проверка `Origin` и `Sec-Fetch-Site` |
| CSP | `default-src 'self'; script-src 'self' 'nonce-…' 'strict-dynamic'; style-src 'self' 'unsafe-inline'` (до перехода на nonce для стилей); `img-src 'self' data: blob:`; `connect-src 'self'`; `frame-ancestors 'none'`; `base-uri 'none'`; `form-action 'self'`. Сначала — `Report-Only` |
| HSTS | `max-age=31536000; includeSubDomains` (preload — после стабилизации домена) |
| Прочие заголовки | `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy` (камера/микрофон/геолокация — off) |
| Кеширование | Ответы с ПДн — `Cache-Control: private, no-store` |
| Ограничения запросов | Тело: 1 МБ JSON по умолчанию, загрузки — отдельные эндпоинты с лимитом и потоковой обработкой; таймауты на ATLAS |
| Rate limiting | ATLAS (грубый, по IP) + JUPITER (по аккаунту и операции, Redis token bucket, Bucket4j); ответ `429` + `Retry-After` |
| Валидация | Bean Validation на всех DTO; длины строк; белые списки для сортировки/фильтров; запрет неизвестных полей JSON |
| Ошибки | Problem Details без стектрейсов и внутренних сообщений |
| XSS | React-экранирование; запрет `dangerouslySetInnerHTML` (lint-правило), санитизация Markdown от AI (rehype-sanitize) |
| SQLi | Только параметризованные запросы (JPA/JdbcTemplate); запрет конкатенации в `@Query` (code review + SAST) |
| Загрузка файлов | Проверка типа по содержимому, лимит размера, антивирус (ClamAV) в фоновой задаче до публикации, хранение в приватном bucket, отдача по presigned URL (TTL 5 мин) с `Content-Disposition: attachment` |

---

## 4. Авторизация (RBAC + ABAC)

**Принцип:** backend — единственный источник решения о доступе. Frontend скрывает недоступное только для удобства.

### 4.1 Модель

- `Account` → несколько `Membership` (организация + период действия) → несколько `RoleAssignment` (роль + область `scope_org_id`).
- `Role` → набор `Permission` (`grade:edit`, `attendance:mark`, `enrollment:manage`, `report:export`, `audit:read`, …).
- Решение: `allow = hasPermission(activeMembership, action, scope) ∧ attributePolicy(principal, resource, context)`.

### 4.2 Роли и ключевые атрибутные правила

| Роль | Область | Атрибутные ограничения |
|---|---|---|
| STUDENT | собственные данные | только свой `person_id` |
| PARENT | дети | только `guardianship.status = VERIFIED`; только разрешённые учреждением категории данных |
| TEACHER | назначенные группы и предметы | `teaching_assignment(teacher, group, subject, term)` существует; редактирование — пока период открыт |
| CLASS_TEACHER / CURATOR | своя группа | чтение всех предметов своей группы; без изменения чужих оценок |
| REGISTRAR | учреждение | зачисления, документы; без изменения оценок |
| DEPARTMENT_HEAD / DEAN | кафедра / факультет | чтение в области; утверждение ведомостей |
| DIRECTOR / RECTOR | учреждение | чтение; исправление закрытых оценок — только с обоснованием, step-up и аудитом |
| INSTITUTION_ADMIN | учреждение | структура, пользователи, роли до уровня INSTITUTION_ADMIN (не выше), без доступа к другим учреждениям |
| REGIONAL_ANALYST | регион | только агрегаты, k ≥ 10 |
| GOVERNMENT_ANALYST | страна / уполномоченная область | только агрегаты, k ≥ 10 |
| PLATFORM_ADMIN | платформа | tenants, флаги, здоровье; **нет** доступа к персональным образовательным данным по умолчанию |
| SECURITY_ADMIN | платформа | журналы безопасности, блокировка аккаунтов, утверждение аварийного доступа |
| AUDITOR | по назначению | только чтение `audit_events` |

### 4.3 Защита от IDOR/BOLA и эскалации

- Каждый use case получает ресурс через запрос **с условием tenant и области**, а не `findById` с последующей проверкой.
- Ресурс другого tenant → `404`.
- Выдать роль может только тот, у кого есть `role:assign` для этой роли в этой области, и только роль **не выше** собственной; нельзя выдать роль себе.
- Изменение ролей и memberships → step-up, аудит, уведомление пользователя.

### 4.4 Аварийный доступ (break-glass)

Запрос с обоснованием → утверждение вторым лицом (SECURITY_ADMIN) → временный грант (≤ 4 ч, область — конкретный tenant) → все действия помечаются в аудите → автоматический отчёт учреждению.

---

## 5. Секреты и инфраструктура

- Секреты — только из окружения/секрет-хранилища (на pilot: файлы с правами 0400 через systemd credentials или Docker secrets; в scaled — Vault/облачный KMS). В репозитории — только `.env.example`.
- Secret scanning (gitleaks) в CI и pre-commit.
- PostgreSQL и Redis — без публичных адресов; TLS между сервисами в scaled-профиле; Redis с ACL и паролем.
- Контейнеры: непривилегированный пользователь, read-only root FS, минимальный JRE-образ, без shell в production-образе (distroless/chiseled), сканирование образов (Trivy).
- Минимальные привилегии для ролей БД (DATABASE_DESIGN.md §6).
- Доступ инженеров к production — через bastion/VPN с MFA, журналируется.

---

## 6. AI-безопасность

См. ADR-0006. Кратко: system prompt только на сервере; лимиты; квоты; RAG с проверкой прав; tool calls от имени пользователя, только read-only; вывод модели — недоверенный текст (санитизация при рендеринге); без ПДн учащихся во внешних провайдерах по умолчанию; AI не принимает официальных решений.

---

## 7. Логирование и аудит

- Структурированные JSON-логи с `correlationId`, `tenantId`, `accountId` (UUID), без паролей, токенов, cookie, ID сессий, текстов AI-диалогов и значений оценок.
- `audit_events` — append-only, срок хранения 3 года (уточнить юридически), экспорт для AUDITOR.
- События безопасности (неудачные входы, блокировки, отказ в доступе, изменение ролей, break-glass) → метрики и алерты SENTINEL.

---

## 8. Процесс

- Security review для каждого PR, затрагивающего `identity`, `access`, `journal`, `audit`, `governance`.
- В CI: SAST (Semgrep/CodeQL), dependency scanning (OWASP Dependency-Check или `mvn` + GitHub Dependabot, `npm audit`), secret scanning, образы (Trivy), lint-правила безопасности.
- DAST (OWASP ZAP baseline) — по staging перед каждым релизом; полноценный pentest — до пилота (Phase 11), только в согласованных окнах.
- Ответственное раскрытие: `SECURITY.md` в корне репозиториев с контактом.
- Инцидент-реагирование — [INFRASTRUCTURE.md](INFRASTRUCTURE.md) §6 (runbook «Security incident»).
