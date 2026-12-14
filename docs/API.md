# MurasAI ENGP — API

Соглашения — [ADR-0007](adr/0007-api-conventions.md). Источник истины после Phase 1 — OpenAPI, сгенерированный из кода (`/v3/api-docs` во внутренних окружениях); этот документ описывает принципы и текущее состояние.

---

## 1. Текущий API (legacy, `Muras_Server` @ `da1b68e`)

Все ответы — без версии, без Problem Details. Аутентификация — cookie `JSESSIONID`.

| Метод | Путь | Доступ | Запрос | Ответ | Статус в frontend |
|---|---|---|---|---|---|
| POST | `/api/auth/login` | public | `{email, password}` | `text/plain`: `Login success` / `Invalid credentials` (всегда 200) | используется |
| GET | `/api/auth/me` | public | — | `text/plain`: имя или `Not logged in` (всегда 200) | используется ×3 |
| POST | `/api/auth/logout` | auth | — | 204 | используется |
| GET | `/api/user/profile` | auth | — | `{userName, avatarBg, email, aiRatingKey, aiGrade}` | **не используется** |
| GET | `/api/stats` | auth | — | `{avgScorePercent, aiRatingKey, testsCompleted, learningHours, aiGrade}` (демо) | **не используется** |
| GET | `/api/analytics` | auth | — | `{stats, progress[], subjects[], skills[]}` (демо) | **не используется** |
| GET | `/api/schedule?date=` | auth | ISO date | `{dayOfWeek, lessons[], events[], eventDays[]}` | **не используется** |
| GET | `/api/study-plan` | auth | — | `[{dayKey, taskKey, completed, sortOrder}]` | **не используется** |
| GET | `/api/tests` | auth | — | `[{titleKey, scorePercent}]` | используется страницей «Тест» (по ошибке) |
| POST | `/api/tests/generate` | auth | `{topic, difficulty}` | `{titleKey, scorePercent}` — **фиктивный** результат | **не используется** |
| GET | `/api/web-tests` | auth | — | `[{titleKey, difficultyKey, progressPercent}]` | **не используется** |
| POST | `/api/chat` | auth | `{messages:[{role, content}]}` | `{reply}` | **не вызывается** (frontend обращается к несуществующему `/api/chat` на своём origin) |

Неаутентифицированный доступ к защищённым маршрутам → `403` (должен быть `401`).

Frontend route handler: `POST /api/generate-tests` (Next.js) — без аутентификации, возвращает случайные оценки. Подлежит удалению.

Судьба legacy-эндпоинтов: остаются до замены соответствующих экранов, затем отключаются флагом `murasai.legacy.enabled=false` (ADR-0010). `POST /api/tests/generate` и `/api/generate-tests` — удаляются в P1 как фиктивные.

---

## 2. Целевой API `/api/v1` (каркас)

Ниже — ресурсы первого коммерческого релиза (PRD §5). Поля — ориентировочные; окончательная схема — OpenAPI.

### Сессия и контекст

| Метод | Путь | Описание |
|---|---|---|
| GET | `/auth/login?returnTo=` | Начало OIDC-входа (redirect) |
| POST | `/auth/logout` | Выход (CSRF) |
| GET | `/api/v1/me` | `{account, memberships[], activeMembership, permissions[], locale, mfaEnrolled}` |
| PUT | `/api/v1/me/active-membership` | Переключение организации/роли `{membershipId}` → новая ротация сессии |
| GET | `/api/v1/me/sessions` | Активные сессии (Security Center) |
| DELETE | `/api/v1/me/sessions/{id}` | Завершить сессию |
| GET | `/api/v1/me/security-events` | Последние события безопасности пользователя |

### Muras Campus

| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/v1/org-units?parentId=` | Узлы иерархии текущего tenant |
| POST | `/api/v1/org-units` | Создать узел (INSTITUTION_ADMIN) |
| GET/POST | `/api/v1/academic-years`, `/api/v1/terms` | Учебные годы, периоды |
| GET/POST | `/api/v1/subjects` | Предметы |
| GET/POST | `/api/v1/groups` | Группы |
| GET/POST | `/api/v1/groups/{id}/enrollments` | Контингент группы |
| POST | `/api/v1/imports/enrollments` | Импорт CSV (асинхронно, `202` + job) |
| GET | `/api/v1/jobs/{id}` | Статус фоновой задачи |
| GET/POST | `/api/v1/teaching-assignments` | Назначения преподавателей |
| POST | `/api/v1/invitations` | Пригласить пользователя с ролью (`Idempotency-Key`) |

### Muras Journal

| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/v1/gradebooks/{teachingAssignmentId}` | Журнал: колонки, учащиеся, оценки (один запрос) |
| POST | `/api/v1/gradebooks/{id}/columns` | Новая колонка (работа/урок) |
| PUT | `/api/v1/grade-entries/batch` | Пакетное сохранение `[{enrollmentId, columnId, value, version}]` → поячеечные результаты, 409 для конфликтов |
| GET | `/api/v1/grade-entries/{id}/history` | История изменений |
| GET/PUT | `/api/v1/lessons/{id}/attendance` | Посещаемость урока |
| GET | `/api/v1/students/{personId}/diary?from=&to=` | Дневник (учащийся/родитель) |

### Scheduling, Communication, Intelligence

| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/v1/timetable?groupId=&week=` | Расписание группы |
| GET | `/api/v1/me/timetable?week=` | Персональное расписание |
| GET/POST | `/api/v1/announcements` | Объявления |
| POST | `/api/v1/tutor/conversations` | Новый диалог с AI |
| POST | `/api/v1/tutor/conversations/{id}/messages` | Сообщение, ответ — SSE `text/event-stream` |

---

## 3. Пример ошибки

```http
HTTP/1.1 409 Conflict
Content-Type: application/problem+json
X-Request-Id: 01JF8Q2...

{
  "type": "https://docs.murasai.example/problems/version-conflict",
  "title": "Запись была изменена другим пользователем",
  "status": 409,
  "code": "VERSION_CONFLICT",
  "instance": "/api/v1/grade-entries/batch",
  "correlationId": "01JF8Q2...",
  "conflicts": [{ "enrollmentId": "…", "columnId": "…", "currentVersion": 8 }]
}
```

`type` — стабильный URI-идентификатор; домен указан условно.

---

## 4. Контрактное тестирование

- Snapshot `openapi.json` в репозитории backend; CI сравнивает (openapi-diff) и блокирует ломающие изменения без новой версии.
- Frontend генерирует типы (`openapi-typescript`) из того же snapshot; рассинхронизация ловится `tsc`.
- Ключевые сценарии покрываются интеграционными тестами MockMvc/RestAssured (TESTING.md).
