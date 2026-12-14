# MurasAI — Аудит репозиториев (Phase 0)

Дата аудита: 2026-12-14
Объект: `MurasAI` (frontend, ветка `v.1.0.0` → `27be82c`) и `Muras_Server` (backend, `da1b68e`).
Метод: чтение всего исходного кода, сборка, типизация, lint, `npm audit`, запуск backend на локальной временной PostgreSQL 16 и ручные HTTP-пробы.

> Всё, что помечено **[проверено]**, воспроизведено командами во время аудита. Остальное — результат чтения кода.

---

## 1. Сводка

| Показатель | Значение |
|---|---|
| Frontend | Next.js 16.1.6, React 19.2.3, TypeScript (strict), Tailwind 4, ~4 500 строк, 0 тестов |
| Backend | Spring Boot 4.0.4, Spring Security 7.0.4, Hibernate 7.2.7, Flyway 11.14, Java 17, ~1 300 строк, 1 тест |
| БД | PostgreSQL, 1 миграция (`V1__schema.sql`), 11 таблиц, все данные привязаны к `user_id` |
| Реальная функциональность | Вход/выход по cookie-сессии. Всё остальное — демо-данные или заглушки |
| Сборка frontend | `next build` ✅; `tsc --noEmit` ❌ (1 ошибка); `eslint` ❌ (3 ошибки, 2 предупреждения) **[проверено]** |
| Сборка backend | `mvn package` ✅; `mvn test` ❌ — единственный тест требует живой PostgreSQL **[проверено]** |
| Уязвимости зависимостей | `npm audit --omit=dev`: 13 (1 critical — `next`, 8 high) **[проверено]** |
| Критические проблемы безопасности | 3 (CORS-утечка данных, демо-аккаунт в production, отсутствие защиты от перебора) |

**Вывод.** Проект — работающий хакатонный прототип с аккуратной визуальной основой. Как основа коммерческого GovTech-продукта он пригоден только частично: сохраняем стек (Next.js + Spring Boot + PostgreSQL + Flyway), UI-оболочку, i18n-тексты и cookie-сессии. Доменная модель, авторизация, модель данных и почти все экраны должны быть построены заново поверх этой основы. Мультиарендности, ролей, аудита и реальных образовательных данных нет.

---

## 2. Что уже есть и что стоит сохранить

| Что | Где | Оценка |
|---|---|---|
| Сессия в HttpOnly + Secure cookie, токены не лежат в `localStorage` | `AuthService.java`, `application.properties:20-21` | ✅ Верное направление, сохраняем |
| BCrypt для паролей | `SecurityConfig.java:30` | ✅ Можно мигрировать |
| Flyway + `ddl-auto=validate` | `application.properties:9-12` | ✅ Сохраняем |
| `spring.jpa.open-in-view=false` | `application.properties:10` | ✅ |
| DTO как Java records, `@Valid` | `dto/*` | ✅ |
| TypeScript `strict: true` | `tsconfig.json` | ✅ |
| Три языка интерфейса (en/ru/kg) | `src/locales.ts` | ✅ Тексты переиспользуем, механизм заменяем |
| Светлая и тёмная темы, адаптивный sidebar | `ThemeContext.tsx`, `Sidebar.tsx` | ✅ Основа для дизайн-системы |
| Набор примитивов `page-shell` | `components/ui/page-shell.tsx` | ⚠️ Переработать в токены |
| AI-чат через backend (Groq) | `ChatService.java` | ⚠️ Идея верная, реализация небезопасна |

---

## 3. Находки

Важность: **Critical** — эксплуатируется сейчас и ведёт к утечке данных или компрометации; **High** — серьёзный риск или блокер для пилота; **Medium** — нужно исправить до пилота; **Low** — технический долг.

### 3.1 Безопасность

| ID | Важность | Проблема | Файлы | Доказательство |
|---|---|---|---|---|
| SEC-01 | **Critical** | CORS разрешает запросы с cookie с **любого** поддомена `*.vercel.app`. Любой человек может бесплатно развернуть сайт на Vercel и читать данные залогиненного пользователя, который зайдёт на этот сайт | `application.properties:17`, `SecurityConfig.java:91-95` | **[проверено]** `Origin: https://evil-attacker.vercel.app` → `200`, `Access-Control-Allow-Origin: https://evil-attacker.vercel.app`, `Access-Control-Allow-Credentials: true`, тело содержит email и имя |
| SEC-02 | **Critical** | Демо-аккаунт `student@muras.ai` / `password123` создаётся при **каждом** запуске в **любом** профиле, включая production. Пароль опубликован в README | `config/DemoDataSeeder.java:12-59`, `README.md` | **[проверено]** вход в БД, созданную с нуля |
| SEC-03 | **Critical** | Нет rate limiting и блокировки при переборе пароля | `AuthService.java:29-33`, `SecurityConfig.java` | **[проверено]** 30 неудачных входов подряд → все `200`, без задержки |
| SEC-04 | High | CSRF отключён, при этом cookie выставлены с `SameSite=None`. `POST /api/auth/logout` можно вызвать с любого сайта. С `*.vercel.app` доступны все изменяющие запросы | `SecurityConfig.java:44`, `application.properties:20` | Код; logout без тела — «простой» CORS-запрос |
| SEC-05 | High | AI-чат принимает от клиента сообщения с любой ролью, включая `system`, и сообщения любой длины. Нет квот, лимитов и таймаута. Текст учащегося без фильтрации уходит внешнему провайдеру (Groq, США) | `dto/ChatMessageDto.java`, `service/ChatService.java:34-72` | **[проверено]** `role: "system"` принят; сообщение 2 МБ → `200` |
| SEC-06 | High | Сессии хранятся в памяти Tomcat: Redis-автоконфигурация отключена. Горизонтальное масштабирование и централизованный отзыв сессий невозможны, рестарт разлогинивает всех | `application.properties:13-15` | Код |
| SEC-07 | High | Нет модели авторизации: каждому пользователю выдаётся одна глобальная роль `ROLE_USER`. Нет организаций, членств и проверки владения ресурсом | `AuthService.java:40` | Код |
| SEC-08 | Medium | Нет смены идентификатора сессии при входе (session fixation) | `AuthService.java:42-45` (ручной `saveContext` без `SessionAuthenticationStrategy`) | **[проверено]** повторный вход с существующим `JSESSIONID` не выдаёт новый cookie |
| SEC-09 | Medium | Перечисление аккаунтов по времени ответа: для несуществующего email BCrypt не вызывается | `AuthService.java:30-31` | **[проверено]** 87 мс (существует) против 8 мс (не существует) |
| SEC-10 | Medium | Неудачный вход возвращает `200 "Invalid credentials"`. Клиент сравнивает строки. Мониторинг не видит неудачных входов | `AuthController.java:19-26`, `lib/api.ts:155-167` | **[проверено]** |
| SEC-11 | Medium | Неаутентифицированный запрос получает `403` вместо `401`; ошибки до контроллера (битый JSON) тоже превращаются в `403` | `SecurityConfig.java` (нет `AuthenticationEntryPoint`, `/error` не открыт) | **[проверено]** |
| SEC-12 | Medium | `GlobalExceptionHandler` возвращает клиенту `ex.getMessage()`. Нет единого формата ошибок (Problem Details) | `GlobalExceptionHandler.java:19-25` | Код |
| SEC-13 | Medium | Запасные учётные данные БД `murasai/murasai` в конфигурации по умолчанию | `application.properties:6-8` | Код |
| SEC-14 | Medium | Имя пользователя передаётся стороннему сервису `ui-avatars.com` без согласия и договора — утечка персональных данных | `Sidebar.tsx:150`, `personal/page.tsx:31` | Код |
| SEC-15 | Medium | Нет CSP и HSTS. Next.js не задаёт заголовки безопасности | `next.config.ts` | Код |
| SEC-16 | Medium | Docker-образ backend работает от root, использует полный JDK, копирует весь контекст (`COPY . .`), нет healthcheck | `Dockerfile` | Код |
| SEC-17 | High | 13 известных уязвимостей npm-зависимостей, включая critical в `next` (<=16.4.4) | `package-lock.json` | **[проверено]** `npm audit` |
| SEC-18 | Low | Неиспользуемые зависимости расширяют поверхность атаки цепочки поставок: `axios`, `formidable`, `openai`, `next-intl`, `react-countup`, `react-intersection-observer`. Фактически не используются также `framer-motion` и `react-type-animation` (используются только мёртвыми компонентами) | `package.json` | grep по импортам |
| SEC-19 | Medium | Route handler `/api/generate-tests` не защищён аутентификацией (matcher middleware не покрывает `/api`), читает файл любого размера в память и возвращает **случайные** оценки | `src/app/api/generate-tests/route.js:1-28` | Код |
| SEC-20 | Low | `spring.flyway.baseline-on-migrate=true`: на непустой БД `V1` будет тихо пропущена | `application.properties:12` | Код |
| SEC-21 | Low | Включена H2-консоль в dev-профиле | `application-dev.properties:6` | Код |

Секретов в истории git обоих репозиториев не найдено (поиск по шаблонам ключей и именам файлов `.env*`) **[проверено]**. В ранних коммитах frontend ключ OpenAI/Groq читался из `process.env`, а не из кода.

### 3.2 Фиктивная функциональность и mock-данные

| ID | Важность | Проблема | Файлы |
|---|---|---|---|
| MOCK-01 | High | **AI-чат не работает.** Frontend отправляет `POST /api/chat` на origin Next.js, но этот route handler удалён в коммите `27be82c`. Ответ 404 → «Ошибка при отправке на AI». Backend-эндпоинт `/api/chat` существует, но не вызывается | `lib/api.ts:11-31`, git `27be82c` |
| MOCK-02 | High | Главная, Аналитика, Профиль, План подготовки, Генератор тестов, Расписание показывают **захардкоженные** значения (82 %, 24 теста, 12 часов, A+, недельное расписание, события апреля) | `(dashboard)/page.tsx:32-51`, `analytics/page.tsx:16-21`, `personal/page.tsx:64-67`, `plan/page.tsx:16-22`, `tests/page.tsx:24-28`, `schedule/page.tsx:50-215, 301+`, `charts/*.tsx` |
| MOCK-03 | High | Backend `POST /api/tests/generate` **фабрикует результат**: любая тема сводится к одному из 6 названий, балл задан константой по сложности (88/80/72), счётчик `testsCompleted` растёт. Тест не создаётся и не проходится | `UserDataService.java:99-122, 180-188` — **[проверено]** «Quantum mechanics», hard → `Algebra, 72%` дважды, счётчик 24 → 26 |
| MOCK-04 | High | Статистика и аналитика — статические строки в таблицах `user_stats`, `analytics_*`, ни из чего не вычисляются | `V1__schema.sql`, `DemoDataSeeder.java:180-219` |
| MOCK-05 | Medium | Страница «Тест» вызывает `/api/tests` (результаты), а не `/api/web-tests`. Сложность захардкожена, кнопка «Начать тест» показывает тост «в разработке» | `webtest/page.tsx:27-42, 74-77`, `lib/api.ts:132-153` |
| MOCK-06 | Medium | Форма генерации теста ничего не отправляет (`onSubmit={e => e.preventDefault()}`), поле файла не используется | `tests/page.tsx:106-139` |
| MOCK-07 | Medium | Искусственные задержки `setTimeout(400)` имитируют загрузку | `tests/page.tsx:30-33`, `plan/page.tsx:24-27`, `Chat.tsx:27-30` |
| MOCK-08 | Low | Расписание в выходные возвращает понедельник; у событий нет года; `schedule_event_days` повторяет одни и те же числа каждый месяц | `UserDataService.java:170-178`, `V1__schema.sql:52-67` — **[проверено]** воскресенье → `dayOfWeek: 0` |

Из 9 backend-эндпоинтов frontend использует только 4: `login`, `logout`, `me` и `tests`. Эндпоинты `stats`, `analytics`, `schedule`, `study-plan`, `web-tests`, `user/profile`, `tests/generate`, `chat` не вызываются.

### 3.3 Архитектура и производительность

| ID | Важность | Проблема | Файлы |
|---|---|---|---|
| ARC-01 | High | **Модель развёртывания противоречива.** Middleware на сервере Next.js пересылает в backend cookie origin'а frontend. При раздельных доменах (Vercel + отдельный API) cookie `JSESSIONID` принадлежит домену API и на сервер Next.js не приходит, поэтому middleware будет перенаправлять уже вошедшего пользователя на `/login`. Схема работает только когда frontend и API на одном сайте | `middleware.ts:6-20`, `application.properties:17,20` |
| ARC-02 | Medium | Тройная проверка сессии при каждой загрузке: middleware (server→backend на **каждой** навигации), `AuthGuard.checkAuth()` и `UserContext.fetchCurrentUser()` — 3 запроса к `/api/auth/me`. Middleware добавляет к TTFB полный round-trip до backend | `middleware.ts`, `AuthGuard.tsx:17-28`, `UserContext.tsx:23-38` |
| ARC-03 | Medium | Весь dashboard — клиентский (`"use client"` в layout). Server Components не используются, всё ждёт `isLoaded` из `localStorage`, поэтому сначала рисуются скелетоны → хуже LCP и CLS | `(dashboard)/layout.tsx:1`, `LanguageContext.tsx`, все страницы |
| ARC-04 | Medium | Шрифт Inter подключён только с `subsets: ["latin"]` — кириллица (в т. ч. кыргызские `ң ө ү`) рисуется fallback-шрифтом | `app/layout.tsx:5` |
| ARC-05 | Medium | Код языка `kg` (это код языка конго), для кыргызского по ISO 639-1 нужен `ky`. Все словари (481 строка) грузятся в клиентский bundle. `next-intl` установлен, но не используется | `locales.ts`, `LanguageContext.tsx:41` |
| ARC-06 | Medium | `middleware.ts` устарел в Next.js 16 (теперь `proxy.ts`) | build log |
| ARC-07 | Medium | Нет единого API-клиента, обработки 401/403/409/422/429/5xx, кеша запросов и retry-политики | `lib/api.ts` |
| ARC-08 | Medium | `ChatService` использует `RestClient.create()` без таймаутов, синхронно и без streaming. Зависший провайдер займёт потоки Tomcat | `ChatService.java:34, 55-62` |
| ARC-09 | Low | Нет пагинации ни в одном списке. N+1 сейчас нет (нет JPA-ассоциаций), но `getAnalytics` делает 4 последовательных запроса | `UserDataService.java` |
| ARC-10 | Low | В приложении одновременно Jackson 2 (`com.fasterxml`, ручной бин `ObjectMapper`) и Jackson 3 (по умолчанию в Boot 4) | `AppConfig.java`, jar-зависимости **[проверено]** |
| ARC-11 | Low | Пакеты по техническим слоям (`controller/service/repository`), один «божественный» `UserDataService` на 11 репозиториев | `service/UserDataService.java` |

### 3.4 База данных и миграции

| ID | Важность | Проблема | Файлы |
|---|---|---|---|
| DB-01 | High | Нет сущностей организации, членства, роли, предмета, группы, учебного периода. Все таблицы привязаны к `user_id` — учебные данные смоделированы как личные настройки пользователя | `V1__schema.sql` |
| DB-02 | Medium | Уникальность `users.email` чувствительна к регистру, а поиск — нет (`findByEmailIgnoreCase`). Можно создать `A@x` и `a@x` | `V1__schema.sql:3`, `UserRepository.java` |
| DB-03 | Medium | Время урока — `VARCHAR(8)`. Нет CHECK-ограничений (балл 0–100, день недели), нет `created_at/updated_at`, нет `version` для optimistic locking, нет аудита изменений | `V1__schema.sql` |
| DB-04 | Medium | В БД хранятся CSS-классы Tailwind и emoji (`accent_class`, `color_class`, `icon`) — представление смешано с данными | `V1__schema.sql:42,61-62` |
| DB-05 | Medium | Dev-профиль с H2 сломан: H2 не знает `TIMESTAMPTZ`, а README предлагает этот способ запуска | **[проверено]** `Unknown data type: "TIMESTAMPTZ"` |
| DB-06 | Low | README backend ссылается на `docker compose up -d`, но `docker-compose.yml` в репозитории нет | `README.md` |

### 3.5 Качество, тесты, CI

| ID | Важность | Проблема | Файлы |
|---|---|---|---|
| QA-01 | High | Тестов практически нет: backend — 1 smoke-тест, который падает без PostgreSQL; frontend — 0. CI отсутствует в обоих репозиториях | `MurasaiBackendApplicationTests.java` |
| QA-02 | Medium | `tsc --noEmit` падает: импорт `.jpg` без декларации (`next-env.d.ts` в `.gitignore`) | `Sidebar.tsx:7` |
| QA-03 | Medium | ESLint: 3 ошибки (`set-state-in-effect` ×2, impure-вызов в render в `schedule/page.tsx:611`), 2 предупреждения (`<img>`) | `ThemeContext.tsx:24`, `LanguageContext.tsx:42`, `schedule/page.tsx:611` |
| QA-04 | Low | Мёртвый код: `components/ui/sidebar.tsx` (726 строк) и цепочка `sheet/tooltip/separator/button/input/skeleton/use-mobile` нигде не используются; `AnimatedText`, `FadeText` не используются | `src/components/**` |
| QA-05 | Low | Дублирование: одинаковые 4 StatCard с одинаковыми числами в 3 страницах; URL аватара в 2 местах; недельное расписание продублировано во frontend и в seeder | см. MOCK-02 |
| QA-06 | Low | Устаревшие README: frontend описывает FastAPI/OpenAI, backend — несуществующий compose | `README.md` (оба) |
| QA-07 | Low | Закомментированный код и смешанные комментарии в `SecurityConfig` | `SecurityConfig.java:64-82` |

---

## 4. Проверка API-контрактов

| Эндпоинт | Backend | Frontend | Расхождение |
|---|---|---|---|
| `POST /api/auth/login` | `text/plain` «Login success» / «Invalid credentials», всегда 200 | сравнение строки | Нет кодов статуса, нет структуры |
| `GET /api/auth/me` | `text/plain` имя или «Not logged in», всегда 200 | сравнение строки в 3 местах | То же |
| `POST /api/auth/logout` | 204 | ✅ | — |
| `GET /api/tests` | `[{titleKey, scorePercent}]` | тип `WebTestDto` с этими полями на странице «Тест» | Семантика перепутана (MOCK-05) |
| `GET /api/web-tests` | `[{titleKey, difficultyKey, progressPercent}]` | не вызывается | — |
| `POST /api/chat` | `{reply}` | вызывается **на origin frontend** | Сломано (MOCK-01) |
| `stats`, `analytics`, `schedule`, `study-plan`, `user/profile`, `tests/generate` | реализованы | не вызываются | Frontend показывает константы |

Нет версионирования (`/api/v1`), OpenAPI, пагинации, Problem Details, correlation ID и idempotency keys.

---

## 5. Технический долг: итог

1. **Безопасность периметра** (SEC-01…04) — исправить немедленно, ещё до любой разработки функций (см. backlog P0).
2. **Модель домена** — отсутствует; потребуется новая схема, при этом старые таблицы не удаляем (см. `DATABASE_DESIGN.md`, раздел «Миграция»).
3. **Авторизация** — отсутствует; строится в Phase 2 вместе с Muras ID и мультиарендностью.
4. **Frontend** — UI-оболочка годится, слой данных нужно создать заново (typed client + TanStack Query), i18n перевести на `next-intl` с кодом `ky`.
5. **Тесты и CI** — с нуля.

Приоритизированные задачи — в [`BACKLOG.md`](BACKLOG.md).
