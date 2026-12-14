# MurasAI ENGP — Проектирование базы данных (GAIA)

PostgreSQL 16+ — единственный транзакционный источник истины. Миграции — Flyway. Мультиарендность — ADR-0003. Сосуществование с унаследованной схемой — ADR-0010.

---

## 1. Текущее состояние (V1)

11 таблиц: `users`, `user_stats`, `study_plan_items`, `test_results`, `web_tests`, `schedule_lessons`, `schedule_events`, `schedule_event_days`, `analytics_progress`, `analytics_subjects`, `analytics_skills`. Все, кроме `users`, — демо-данные одного пользователя. Проблемы: AUDIT DB-01…DB-06.

---

## 2. Принципы

1. **Идентификаторы**: `id UUID` (UUIDv7 — монотонный, удобен для B-tree), генерируется приложением. Наружу отдаётся только UUID.
2. **Tenant**: каждая таблица с данными учреждения — `tenant_id UUID NOT NULL`; уникальность и FK — составные с `tenant_id`.
3. **Аудит полей**: `created_at TIMESTAMPTZ NOT NULL DEFAULT now()`, `updated_at`, `created_by`, `updated_by` (UUID аккаунта).
4. **Optimistic locking**: `version BIGINT NOT NULL DEFAULT 0` на изменяемых сущностях (`@Version`).
5. **Мягкое удаление** — только где этого требует учёт (зачисления, оценки: статус `VOIDED`, а не DELETE). Физическое удаление ПДн — по политике хранения (DATA_GOVERNANCE.md).
6. **Время** — `TIMESTAMPTZ` в UTC; локальное время урока — `TIME` + таймзона учреждения.
7. **CHECK-ограничения** для доменных инвариантов; перечисления — `TEXT` + CHECK (легче эволюционировать, чем PG ENUM).
8. **Email** — `CITEXT` или уникальный индекс по `lower(email)`.
9. **Никакого представления в БД** (CSS-классы, emoji) — только смысловые коды.
10. **Индексы — от запросов**: каждый индекс в миграции сопровождается комментарием «какой запрос обслуживает»; проверка `EXPLAIN (ANALYZE, BUFFERS)` на синтетических данных объёма «1 крупное учреждение» (≈ 10 тыс. учащихся, 2 млн оценок).

---

## 3. ER-диаграмма (целевое ядро, Phase 2–6)

```mermaid
erDiagram
  accounts ||--o{ memberships : has
  organizations ||--o{ organizations : parent
  organizations ||--o{ memberships : "in"
  memberships ||--o{ role_assignments : grants
  roles ||--o{ role_permissions : includes
  permissions ||--o{ role_permissions : ""
  role_assignments }o--|| roles : ""
  accounts ||--o| persons : "linked to"
  persons ||--o{ guardianships : "guardian"
  persons ||--o{ guardianships : "ward"

  organizations ||--o{ academic_years : ""
  academic_years ||--o{ terms : ""
  organizations ||--o{ subjects : ""
  organizations ||--o{ groups_ : "contains"
  groups_ ||--o{ enrollments : ""
  persons ||--o{ enrollments : "student"
  groups_ ||--o{ teaching_assignments : ""
  subjects ||--o{ teaching_assignments : ""
  persons ||--o{ teaching_assignments : "teacher"
  terms ||--o{ teaching_assignments : ""

  teaching_assignments ||--o{ timetable_slots : ""
  timetable_slots ||--o{ lesson_instances : ""
  lesson_instances ||--o{ attendance_records : ""
  enrollments ||--o{ attendance_records : ""
  teaching_assignments ||--o{ grade_columns : ""
  grade_columns ||--o{ grade_entries : ""
  enrollments ||--o{ grade_entries : ""
  grade_entries ||--o{ grade_entry_history : ""

  tests ||--o{ test_versions : ""
  test_versions ||--o{ test_items : ""
  question_bank ||--o{ test_items : ""
  test_versions ||--o{ attempts : ""
  persons ||--o{ attempts : ""
  attempts ||--o{ attempt_answers : ""

  accounts {
    uuid id PK
    text external_subject UK "sub из Keycloak"
    citext email UK
    text status "INVITED|ACTIVE|LOCKED|DISABLED"
    timestamptz created_at
    bigint version
  }
  organizations {
    uuid id PK
    uuid parent_id FK
    uuid tenant_id "NULL для страна/регион/гос.орган"
    text type "COUNTRY|REGION|DISTRICT|SCHOOL|COLLEGE|UNIVERSITY|EDUCATION_CENTER|GOVERNMENT_AUTHORITY|BRANCH|FACULTY|DEPARTMENT"
    text code
    jsonb name_i18n "ky, ru, en"
    text timezone
  }
  memberships {
    uuid id PK
    uuid account_id FK
    uuid organization_id FK
    uuid tenant_id
    text status
    date valid_from
    date valid_to
  }
  role_assignments {
    uuid id PK
    uuid membership_id FK
    text role_code
    uuid scope_org_id "узел иерархии"
  }
  persons {
    uuid id PK
    uuid tenant_id
    uuid account_id FK "nullable"
    text family_name
    text given_name
    date birth_date "только при необходимости"
  }
  guardianships {
    uuid tenant_id
    uuid guardian_person_id FK
    uuid ward_person_id FK
    text status "PENDING|VERIFIED|REVOKED"
    uuid verified_by
  }
  groups_ {
    uuid id PK
    uuid tenant_id
    uuid organization_id FK
    uuid academic_year_id FK
    text kind "CLASS|GROUP|SUBGROUP"
    text name
  }
  enrollments {
    uuid id PK
    uuid tenant_id
    uuid person_id FK
    uuid group_id FK
    text status "ACTIVE|TRANSFERRED|WITHDRAWN|GRADUATED"
    date start_date
    date end_date
  }
  teaching_assignments {
    uuid id PK
    uuid tenant_id
    uuid teacher_person_id FK
    uuid group_id FK
    uuid subject_id FK
    uuid term_id FK
  }
  grade_entries {
    uuid id PK
    uuid tenant_id
    uuid grade_column_id FK
    uuid enrollment_id FK
    text value_raw
    numeric value_numeric
    text status "DRAFT|PUBLISHED|VOIDED"
    bigint version
  }
  grade_entry_history {
    uuid id PK
    uuid tenant_id
    uuid grade_entry_id FK
    text old_value
    text new_value
    uuid changed_by
    text reason
    timestamptz changed_at
  }
  attendance_records {
    uuid tenant_id
    uuid lesson_instance_id FK
    uuid enrollment_id FK
    text status "PRESENT|ABSENT|LATE|EXCUSED"
    bigint version
  }
  attempts {
    uuid id PK
    uuid tenant_id
    uuid test_version_id FK
    uuid person_id FK
    text status "IN_PROGRESS|SUBMITTED|GRADED|EXPIRED"
    timestamptz deadline_at
    numeric score
  }
```

`groups_` — таблица `groups` (переименована на диаграмме, т. к. `groups` — служебное слово Mermaid).

### 3.1 Иерархия организаций

Гибкая иерархия: `organizations.parent_id` + closure table `org_closure(ancestor_id, descendant_id, depth)` для быстрых запросов «все узлы под факультетом» и проверки области действия роли (`scope_org_id`). Типы узлов не навязывают одинаковую структуру: школа = учреждение → классы; университет = учреждение → факультет → кафедра → группа.

### 3.2 Служебные таблицы

| Таблица | Назначение |
|---|---|
| `event_publication` | Outbox Spring Modulith (ADR-0005) |
| `jobs` | Очередь фоновых задач |
| `idempotency_keys(key, scope, request_hash, response, created_at)` | ADR-0007, TTL 24 ч (очистка задачей) |
| `audit_events` | Append-only: `id, occurred_at, tenant_id, actor_account_id, actor_membership_id, action, resource_type, resource_id, outcome, ip_hash, user_agent_hash, correlation_id, details jsonb` (без значений ПДн). Права приложения: только `INSERT`/`SELECT` |
| `ai_usage` | Учёт токенов по tenant/пользователю/дню |

---

## 4. Ключевые ограничения (примеры DDL)

```sql
-- Уникальность в рамках tenant + основа для составных FK
CREATE TABLE groups (
  id              uuid PRIMARY KEY,
  tenant_id       uuid NOT NULL,
  organization_id uuid NOT NULL,
  academic_year_id uuid NOT NULL,
  kind            text NOT NULL CHECK (kind IN ('CLASS','GROUP','SUBGROUP')),
  name            text NOT NULL CHECK (length(name) BETWEEN 1 AND 100),
  version         bigint NOT NULL DEFAULT 0,
  created_at      timestamptz NOT NULL DEFAULT now(),
  updated_at      timestamptz NOT NULL DEFAULT now(),
  UNIQUE (tenant_id, id),
  UNIQUE (tenant_id, academic_year_id, name)
);

-- Нельзя сослаться на группу чужого учреждения
CREATE TABLE enrollments (
  id         uuid PRIMARY KEY,
  tenant_id  uuid NOT NULL,
  person_id  uuid NOT NULL,
  group_id   uuid NOT NULL,
  status     text NOT NULL CHECK (status IN ('ACTIVE','TRANSFERRED','WITHDRAWN','GRADUATED')),
  start_date date NOT NULL,
  end_date   date,
  version    bigint NOT NULL DEFAULT 0,
  CHECK (end_date IS NULL OR end_date >= start_date),
  UNIQUE (tenant_id, id),
  FOREIGN KEY (tenant_id, group_id)  REFERENCES groups  (tenant_id, id),
  FOREIGN KEY (tenant_id, person_id) REFERENCES persons (tenant_id, id)
);
-- Один активный студент в группе — один раз
CREATE UNIQUE INDEX uq_enrollment_active
  ON enrollments (tenant_id, group_id, person_id) WHERE status = 'ACTIVE';

-- Одна оценка на ячейку журнала
CREATE UNIQUE INDEX uq_grade_cell
  ON grade_entries (tenant_id, grade_column_id, enrollment_id) WHERE status <> 'VOIDED';
-- Запрос: «журнал группы по предмету за период» → колонки → оценки
CREATE INDEX ix_grade_by_column ON grade_entries (tenant_id, grade_column_id);
-- Запрос: «все оценки учащегося» (дневник, родитель)
CREATE INDEX ix_grade_by_enrollment ON grade_entries (tenant_id, enrollment_id);
```

---

## 5. Производительность и доступ к данным

- **HikariCP**: `maximumPoolSize` по формуле ≈ `(ядра БД × 2) + эффективные диски`, разделённый между экземплярами JUPITER; на pilot — 10–15 на экземпляр. `connectionTimeout` 2 с, `leakDetectionThreshold` 10 с в staging. Отдельный маленький пул для воркеров.
- **Fetch-стратегии**: все ассоциации `LAZY`; для экранов — проекции/DTO-запросы (JPQL `select new`, Spring Data projections) или `@EntityGraph`. Сущности не отдаются в веб-слой.
- **Защита от N+1**: Hibernate `default_batch_fetch_size=50`; в интеграционных тестах счётчик SQL-запросов (datasource-proxy) с порогом на ключевые эндпоинты (журнал группы — ≤ 5 запросов независимо от числа учащихся).
- **Журнал группы** читается одним-двумя запросами по составным индексам; массовое сохранение — batch insert/update (`hibernate.jdbc.batch_size=50`, `order_updates=true`).
- **Cursor-пагинация** по `(sort_key, id)`; `OFFSET` не используется для больших списков.
- **Таймауты**: `statement_timeout` 5 с для API-роли, 5 мин для роли отчётов; `idle_in_transaction_session_timeout` 30 с.
- **Read replicas** — только для отчётов и аналитики. Операции, читающие после записи (журнал, права, попытки теста), всегда идут в primary.

### Partitioning (только после обоснования)

Кандидаты: `grade_entries`, `attendance_records`, `audit_events`, `event_publication`. Порог для рассмотрения: таблица > 100 млн строк или > 100 ГБ, либо необходимость быстро удалять данные по сроку хранения. Схема: `audit_events` — RANGE по месяцу (удаление старых секций); `attendance_records` — RANGE по учебному году. Решение — отдельным ADR с замерами.

---

## 6. Миграции

- Flyway, версии `V{n}__{описание}.sql`; повторяемые `R__` — только для представлений/функций.
- **Expand → migrate → contract**: новая колонка nullable → двойная запись → backfill батчами → NOT NULL (через `CHECK … NOT VALID` + `VALIDATE CONSTRAINT`) → удаление старого в следующем релизе.
- Индексы на больших таблицах — `CREATE INDEX CONCURRENTLY` в отдельной миграции без транзакции (`-- flyway:executeInTransaction=false`).
- `lock_timeout = '5s'` в начале каждой миграции, чтобы не блокировать production.
- Миграции проверяются в CI на PostgreSQL (Testcontainers) — не на H2. Dev-профиль H2 удаляется (AUDIT DB-05).
- `baseline-on-migrate=false` (ADR-0010).
- Роли: `murasai_migrator` (DDL), `murasai_app` (DML без DDL, без BYPASSRLS), `murasai_report` (только чтение агрегатов).

### План перехода с V1

| Миграция | Изменение | Разрушительное? |
|---|---|---|
| V2 | `users`: + `public_id uuid UNIQUE`, `status`, `external_subject UNIQUE`, `updated_at`, `version`; уникальный индекс `lower(email)` (предварительно проверить дубликаты) | Нет |
| V3 | Схема `organizations`, `org_closure`, `memberships`, `roles`, `permissions`, `role_assignments` | Нет |
| V4 | `persons`, `guardianships`, `academic_years`, `terms`, `subjects`, `groups`, `enrollments`, `teaching_assignments` | Нет |
| V5 | `audit_events`, `event_publication`, `jobs`, `idempotency_keys` | Нет |
| V6+ | journal, attendance, scheduling, assessment | Нет |
| Позже | Удаление legacy-таблиц — только с подтверждением владельца | **Да — требует подтверждения** |

---

## 7. Резервное копирование и восстановление

- Непрерывный WAL-архив + ежедневный base backup (pgBackRest или WAL-G) в объектное хранилище в **другой** зоне/площадке, шифрование на стороне клиента.
- PITR: хранение WAL 14 дней (pilot), 30 дней (scaled).
- Ежемесячно — фактическое восстановление в изолированную среду и проверочные запросы (количество строк, контрольные суммы ключевых таблиц). Результат фиксируется в журнале учений.
- RPO/RTO — [INFRASTRUCTURE.md](INFRASTRUCTURE.md) §5.
