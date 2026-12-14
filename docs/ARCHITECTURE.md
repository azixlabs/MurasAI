# MurasAI ENGP — Архитектура

Стиль: **модульный монолит с эволюционным выделением сервисов** (ADR-0001). Диаграммы — Mermaid (рендерятся GitHub).

Статус: целевая архитектура, согласуется по итогам Phase 0. Текущее состояние описано в [AUDIT.md](AUDIT.md).

---

## 1. Кодовые имена компонентов

| Имя | Роль | Технология | Появляется |
|---|---|---|---|
| **ATLAS** | Edge gateway: TLS, маршрутизация `/api` → JUPITER, rate limit, лимиты размера, health checks, WAF-интеграция | Caddy или nginx (pilot), L7 балансировщик (scaled) | Phase 1 (local), Phase 10 (pilot) |
| **AURORA** | Frontend platform | Next.js 16, React 19, TS, Tailwind 4 | есть, перерабатывается |
| **JUPITER** | Core platform: бизнес-логика, REST API | Spring Boot 4, Spring Modulith, Java 21 LTS | есть, перерабатывается |
| **ORION** | Identity & Access: Muras ID | Keycloak (аутентификация) + модуль `access` в JUPITER (авторизация) | Phase 2 |
| **NOVA** | AI-шлюз | модуль `intelligence` в JUPITER, выделяемый при необходимости | Phase 7 |
| **MERCURY** | Фоновые задачи | PostgreSQL outbox + jobs, воркеры = JUPITER в режиме `worker` | Phase 1 (outbox), Phase 8 (воркеры) |
| **GAIA** | Транзакционные данные | PostgreSQL 16+ | есть |
| **PULSE** | Кеш, сессии, лимиты | Redis 7+ (или совместимый Valkey) | Phase 1 |
| **VAULT** | Объектное хранилище | S3-совместимое (MinIO local) | Phase 8 |
| **SENTINEL** | Наблюдаемость | OpenTelemetry, Prometheus, Grafana, Loki | Phase 1 (метрики/логи), Phase 10 (полный стек) |
| **TITAN** | Аналитическое хранилище | ClickHouse или аналог — только при подтверждённой необходимости | после пилота |

Рекомендуется обновить Java target с 17 на 21 LTS (виртуальные потоки для AI-streaming и I/O, поддержка до 2031). Это не блокер.

---

## 2. C4 — уровень 1: System Context

```mermaid
C4Context
title MurasAI ENGP — System Context
Person(student, "Учащийся", "Школьник / студент")
Person(parent, "Родитель")
Person(teacher, "Преподаватель / куратор")
Person(admin, "Администрация учреждения", "Директор, декан, регистратор")
Person(gov, "Аналитик гос. органа", "Только агрегаты")
Person(ops, "Платформенная команда", "Platform / Security admin, аудитор")

System(engp, "MurasAI ENGP", "Журнал, расписание, кампус, экзамены, AI-помощник, документы, аналитика")

System_Ext(email, "Email/SMS провайдер", "Доставка уведомлений")
System_Ext(ai, "AI-провайдеры", "LLM по договору; без ПДн по умолчанию")
System_Ext(isuo, "Государственные образовательные системы", "ИСУО, Түндүк — только после официального согласования")
System_Ext(extidp, "Внешние IdP", "SSO учреждения (OIDC/SAML)")

Rel(student, engp, "HTTPS")
Rel(parent, engp, "HTTPS")
Rel(teacher, engp, "HTTPS")
Rel(admin, engp, "HTTPS")
Rel(gov, engp, "HTTPS")
Rel(ops, engp, "HTTPS + MFA")
Rel(engp, email, "API")
Rel(engp, ai, "API, через NOVA")
Rel(engp, isuo, "Адаптеры; mock только в dev/test")
Rel(engp, extidp, "Identity brokering через Keycloak")
```

Существование публичных API ИСУО и Түндүк, а также права доступа к ним **не предполагаются**. Модуль `integration` содержит только контракты (порты) и документированные mock-адаптеры для dev/test.

---

## 3. C4 — уровень 2: Containers

```mermaid
C4Container
title MurasAI ENGP — Containers (pilot / scaled)
Person(user, "Пользователь")
System_Boundary(engp, "MurasAI ENGP") {
  Container(atlas, "ATLAS", "Caddy/nginx", "TLS, маршрутизация, rate limit, лимит тела")
  Container(aurora, "AURORA", "Next.js", "SSR/RSC, рабочие пространства по ролям")
  Container(jupiter, "JUPITER", "Spring Boot + Modulith", "REST /api/v1, домены, авторизация")
  Container(worker, "MERCURY workers", "JUPITER profile=worker", "Уведомления, документы, импорт, отчёты")
  Container(orion, "ORION", "Keycloak", "Muras ID: вход, MFA, passkeys, SSO")
  ContainerDb(gaia, "GAIA", "PostgreSQL", "Данные, outbox, jobs, аудит")
  ContainerDb(pulse, "PULSE", "Redis", "Сессии, кеш, лимиты, квоты AI")
  ContainerDb(vault, "VAULT", "S3", "Файлы, приватные bucket'ы")
  Container(sentinel, "SENTINEL", "OTel/Prometheus/Grafana/Loki", "Метрики, логи, трассы")
}
System_Ext(ai, "AI-провайдер")
Rel(user, atlas, "HTTPS, один origin")
Rel(atlas, aurora, "/*")
Rel(atlas, jupiter, "/api/*, /auth/*")
Rel(aurora, jupiter, "RSC fetch во внутренней сети, cookie пользователя")
Rel(jupiter, orion, "OIDC code+PKCE, back-channel logout")
Rel(jupiter, gaia, "JDBC (HikariCP)")
Rel(jupiter, pulse, "Spring Session, кеш")
Rel(jupiter, vault, "Presigned URLs")
Rel(worker, gaia, "SKIP LOCKED")
Rel(jupiter, ai, "через модуль intelligence")
Rel(jupiter, sentinel, "OTLP, /actuator/prometheus")
```

---

## 4. C4 — уровень 3: компоненты JUPITER

```mermaid
flowchart TB
  subgraph Web["Web-слой (контроллеры /api/v1)"]
    direction LR
    API[REST-контроллеры модулей]
    SEC[Security filter chain<br/>OIDC login · CSRF · session · rate limit]
    PD[ProblemDetails handler · correlation id]
  end
  subgraph Core["Ядро"]
    direction TB
    identity --> access
    access --> organizations
    organizations --> people
    organizations --> academic
    people --> enrollment
    academic --> enrollment
    enrollment --> journal
    enrollment --> attendance
    academic --> scheduling
    academic --> assessment
    academic --> learning
  end
  subgraph Side["Поддерживающие модули (через события)"]
    audit
    notifications
    communication
    documents
    reporting
    analytics
    intelligence
    integration
    governance
  end
  shared[(shared)]
  API --> Core
  SEC --> access
  Core -. доменные события / outbox .-> Side
  Core --> shared
  Side --> shared
```

Стрелка `A --> B` означает «A вызывает публичный API B». Обратных стрелок нет; обратная связь — событиями (`GradePublished`, `EnrollmentChanged`, `MembershipRevoked`, …).

### Карта модулей

| Модуль | Ответственность | Публичный контракт (пример) | Ключевые таблицы |
|---|---|---|---|
| shared | Value objects, ошибки, `TenantContext` | `TenantId`, `UserId`, `ProblemTypes` | — |
| identity | Аккаунт Muras ID, связь с Keycloak, приглашения, жизненный цикл | `AccountService.findBySubject()`, `InvitationService` | `accounts`, `invitations` |
| access | Memberships, роли, разрешения, политики, аварийный доступ, переключение контекста | `AccessPolicy.check(principal, action, resource)` | `memberships`, `role_assignments`, `permissions`, `break_glass_grants` |
| organizations | Иерархия, типы, настройки tenant | `OrganizationQuery` | `organizations`, `org_closure` |
| people | Профили учащихся/сотрудников/родителей, связи guardian | `PersonQuery`, `GuardianshipService` | `persons`, `guardianships` |
| academic | Учебные годы, периоды, предметы, учебные планы, системы оценивания | `AcademicCalendar`, `GradingScheme` | `academic_years`, `terms`, `subjects`, `curricula`, `grading_schemes` |
| enrollment | Зачисление в группы, переводы, отчисление | `EnrollmentQuery` | `enrollments`, `teaching_assignments` |
| scheduling | Расписание, замены | `TimetableQuery` | `timetable_slots`, `lesson_instances` |
| journal | Оценки, история, закрытие периода, GPA/кредиты | `GradebookService` | `grade_entries`, `grade_entry_history`, `term_results` |
| attendance | Посещаемость | `AttendanceService` | `attendance_records` |
| assessment | Банк вопросов, тесты, версии, попытки | `ExamService` | `question_bank`, `tests`, `test_versions`, `attempts`, `attempt_answers` |
| learning | Материалы, задания, сдачи | `AssignmentService` | `materials`, `assignments`, `submissions` |
| intelligence | AI-gateway (ADR-0006) | `TutorService` | `ai_conversations`, `ai_usage` |
| documents | Шаблоны, справки, согласование, PDF | `DocumentService` | `document_templates`, `documents`, `document_versions` |
| notifications | Каналы, предпочтения, доставка | слушает события | `notifications`, `delivery_attempts` |
| communication | Объявления, сообщения, модерация | `AnnouncementService` | `announcements`, `threads`, `messages` |
| reporting | Асинхронные отчёты | `ReportService` | `report_jobs` |
| analytics | Агрегаты, витрины, k-анонимность | `MetricsQuery` | `agg_*` |
| integration | Порты внешних систем | `StateRegistryPort` | `integration_runs` |
| governance | Классификация, сроки хранения, согласия, экспорт/удаление | `RetentionPolicy` | `consents`, `retention_policies`, `dsr_requests` |
| audit | Журнал аудита (append-only) | `AuditLog.record()` | `audit_events` |

---

## 5. Sequence-диаграммы

### 5.1 Вход через Muras ID (OIDC + BFF)

```mermaid
sequenceDiagram
  autonumber
  actor U as Пользователь
  participant A as ATLAS
  participant F as AURORA
  participant J as JUPITER
  participant K as ORION (Keycloak)
  participant R as PULSE (Redis)
  U->>A: GET /ky/student
  A->>F: proxy
  F-->>U: 302 /auth/login?returnTo=/ky/student (нет cookie)
  U->>A: GET /auth/login
  A->>J: proxy
  J->>R: сохранить state, nonce, PKCE verifier (pre-auth session)
  J-->>U: 302 Keycloak /authorize (code, PKCE S256)
  U->>K: логин + MFA / passkey
  K-->>U: 302 /login/oauth2/code?code&state
  U->>J: callback
  J->>K: POST /token (code + verifier, client secret)
  K-->>J: id_token, access_token, refresh_token
  J->>J: проверить подпись, nonce, aud, iss, затем найти/привязать account
  J->>R: новая сессия (ID ротирован), токены, activeMembership
  J->>J: audit LOGIN_SUCCESS
  J-->>U: 302 returnTo, Set-Cookie __Host-MURAS_SESSION
```

### 5.2 Выставление оценки (защита от IDOR и конкурентных изменений)

```mermaid
sequenceDiagram
  autonumber
  actor T as Преподаватель
  participant J as JUPITER (journal)
  participant AC as access
  participant DB as GAIA
  T->>J: PUT /api/v1/grade-entries/{id}  If-Match: "v7"  X-XSRF-TOKEN
  J->>J: CSRF, сессия, rate limit
  J->>DB: BEGIN, затем SET LOCAL app.tenant_id = <из membership>
  J->>AC: can(principal, GRADE_EDIT, entry)
  AC->>DB: teaching_assignment(teacher, group, subject, term)? период открыт?
  AC-->>J: allow / deny
  alt deny или ресурс другого tenant
    J-->>T: 404 / 403 problem+json
  else allow
    J->>DB: UPDATE grade_entries SET value=?, version=8 WHERE id=? AND version=7
    alt 0 строк
      J-->>T: 409 conflict (кто и когда изменил)
    else 1 строка
      J->>DB: INSERT grade_entry_history + audit_events + event_publication (GradeChanged)
      J->>DB: COMMIT
      J-->>T: 200 ETag "v8"
    end
  end
```

### 5.3 Сдача попытки теста (идемпотентность, ответы скрыты до завершения)

```mermaid
sequenceDiagram
  autonumber
  actor S as Учащийся
  participant J as JUPITER (assessment)
  participant DB as GAIA
  S->>J: POST /api/v1/attempts {testVersionId}  Idempotency-Key: k1
  J->>DB: создать attempt (deadline = now + лимит) — вопросы без правильных ответов
  J-->>S: 201 attempt
  loop автосохранение
    S->>J: PUT /attempts/{id}/answers/{q} (version)
    J->>DB: upsert answer, если attempt.status = IN_PROGRESS и now < deadline
  end
  S->>J: POST /attempts/{id}/submit  Idempotency-Key: k2
  J->>DB: проверить ключ, затем status IN_PROGRESS→SUBMITTED (условный UPDATE)
  J->>J: серверная проверка ответов по test_version
  J->>DB: score, review, событие AttemptGraded
  J-->>S: 200 результат + разбор (только теперь с правильными ответами)
  S->>J: повтор POST submit с k2
  J-->>S: тот же сохранённый ответ (без повторного подсчёта)
```

### 5.4 Деградация при отказе AI

```mermaid
sequenceDiagram
  actor S as Учащийся
  participant J as JUPITER
  participant N as intelligence (NOVA)
  participant P as AI-провайдер
  S->>J: POST /api/v1/tutor/conversations/{id}/messages
  J->>N: квота ok? circuit закрыт?
  alt квота исчерпана
    N-->>S: 429 + Retry-After
  else circuit open
    N-->>S: 503 ai-unavailable (журнал, расписание не затронуты)
  else
    N->>P: stream (timeout 60s, bulkhead)
    P-->>N: токены
    N-->>S: SSE
  end
```

---

## 6. Deployment-диаграммы

### 6.1 Local

```mermaid
flowchart LR
  dev[Разработчик] --> proxy[nginx :8443<br/>или next dev rewrites]
  proxy --> aurora[aurora :3000]
  proxy --> jupiter[jupiter :8080]
  jupiter --> pg[(postgres :5432)]
  jupiter --> redis[(redis :6379)]
  jupiter --> kc[keycloak :8081]
  jupiter --> minio[(minio :9000)]
  jupiter --> mailpit[mailpit :8025]
```

### 6.2 Pilot (один колледж)

```mermaid
flowchart TB
  internet((Интернет)) --> fw[Firewall: 443 only]
  subgraph vm1["VM-1 app (4 vCPU / 8 GB)"]
    atlas[ATLAS Caddy/nginx TLS]
    aurora[AURORA]
    jupiter[JUPITER + worker]
    kc[Keycloak]
    redis[(Redis)]
  end
  subgraph vm2["VM-2 data (4 vCPU / 16 GB, SSD)"]
    pg[(PostgreSQL 16)]
  end
  subgraph vm3["VM-3 ops (2 vCPU / 4 GB)"]
    mon[Prometheus · Grafana · Loki · Alertmanager]
  end
  s3[(S3: файлы, WAL-архив, бэкапы)]
  fw --> atlas
  atlas --> aurora & jupiter
  jupiter --> pg & redis & kc & s3
  pg -- WAL archive / base backup --> s3
  vm1 & vm2 -. метрики .-> mon
```

Сеть: публичен только 443 на ATLAS; SSH — через bastion/VPN; PostgreSQL и Redis слушают только приватный интерфейс.

### 6.3 Scaled

```mermaid
flowchart TB
  lb[L7 балансировщик + WAF] --> a1[AURORA ×N] & j1[JUPITER ×N]
  j1 --> pgp[(PostgreSQL primary)]
  pgp --> pgr[(Replica для отчётов)]
  pgp -. sync/async .-> pgs[(Standby HA)]
  j1 --> rs[(Redis sessions HA)]
  j1 --> rc[(Redis cache)]
  w[MERCURY workers ×M] --> pgp
  j1 --> nova[NOVA AI-gateway]
  j1 --> s3[(Object storage)]
  kc[Keycloak ×2] --> kcdb[(Keycloak DB)]
  j1 --> kc
```

Подробности — [INFRASTRUCTURE.md](INFRASTRUCTURE.md).

---

## 7. Сквозные решения

| Тема | Решение | Где |
|---|---|---|
| Аутентификация | Keycloak + BFF-сессия | ADR-0002 |
| Авторизация | RBAC + ABAC в `access`, проверка в каждом use case | SECURITY.md §4 |
| Мультиарендность | `tenant_id` + составные FK + RLS | ADR-0003 |
| Транзакции | Одна транзакция на команду; события через outbox | ADR-0005 |
| Конкурентность | `version` (optimistic locking) на изменяемых сущностях | DATABASE_DESIGN.md |
| Ошибки | RFC 9457 | ADR-0007 |
| Кеш | Только публичные справочники и вычисленные агрегаты; ключ содержит tenant (и user для персональных) | PERFORMANCE.md |
| Время | `TIMESTAMPTZ` в UTC, таймзона учреждения в настройках tenant (`Asia/Bishkek` по умолчанию) | DATABASE_DESIGN.md |
| Наблюдаемость | OTel-трассировка, JSON-логи без ПДн, RED-метрики | INFRASTRUCTURE.md |
| Graceful degradation | Отказ AI/уведомлений/отчётов не влияет на журнал и расписание | PERFORMANCE.md §6 |
