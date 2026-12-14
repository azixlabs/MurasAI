# ADR-0008. Архитектура frontend (AURORA)

Статус: Proposed · Дата: 2026-12-14

## Контекст

Текущее приложение — один `"use client"`-layout, константы в страницах, свой контекст языка на `localStorage`, тройная проверка сессии, нет слоя данных (AUDIT ARC-02…ARC-07).

## Решение

1. **Одно Next.js-приложение** (App Router) с route groups по рабочим пространствам:
   ```
   src/app/[locale]/
     (public)/login, invite/[token], recover
     (workspace)/
       layout.tsx            ← серверный: загружает principal, выбирает layout по активной роли
       student/...           ← Student Workspace
       teacher/...
       parent/...
       institution/...
       gov/...
       platform/...
       security/...          ← Security Center (для всех)
   ```
   Каждое пространство — отдельный сегмент, поэтому его код не грузится другим ролям (route-based code splitting). Доступ к сегменту проверяет сервер, но окончательное решение принимает backend на каждом API-вызове.
2. **Feature-структура**: `src/features/<domain>/{api,components,hooks,schemas}`; общие примитивы — `src/ui/`; дизайн-токены — `src/styles/tokens.css`.
3. **Данные**: Server Components для первичной загрузки (`fetch` во внутреннюю сеть с cookie, `cache: 'no-store'` для персональных данных); TanStack Query для интерактивных экранов (журнал, тесты). Typed API client генерируется из OpenAPI. Централизованная обработка 401 (перенаправление на вход), 403, 409 (диалог конфликта), 422 (ошибки полей формы), 429 (повтор после `Retry-After`), 5xx (error boundary).
4. **Формы**: React Hook Form + Zod; схемы Zod совпадают с ограничениями OpenAPI.
5. **i18n**: `next-intl`, локали `ky` (по умолчанию для Кыргызстана), `ru`, `en`; сообщения по пространствам имён, грузятся на сервере только для нужной страницы. Текущий код `kg` мигрируется в `ky` (с редиректом сохранённого предпочтения).
6. **Таблицы**: TanStack Table + TanStack Virtual для журнала (сотни строк × десятки колонок), клавиатурная навигация как в электронных таблицах.
7. **Анимация**: CSS-переходы по умолчанию; `motion` (бывш. framer-motion) — только где нужна физика жестов, с `prefers-reduced-motion`.
8. **Шрифт**: Inter с `subsets: ['latin', 'cyrillic', 'cyrillic-ext']` (или другой шрифт с проверенными глифами `Ңң Өө Үү`).
9. **Кеш**: страницы с персональными данными — динамические, `Cache-Control: private, no-store`. Общий кеш (`fetch` cache / CDN) — только для публичных данных. При нескольких экземплярах Next.js — общий cache handler (Redis) или отказ от ISR для приватных страниц.
10. **Удаляются** неиспользуемые зависимости: `axios`, `formidable`, `openai`, `react-countup`, `react-intersection-observer`, `react-type-animation`, а также мёртвые компоненты (AUDIT QA-04). `recharts` остаётся только в динамически загружаемых чанках аналитики.
11. `middleware.ts` → `proxy.ts` (Next.js 16) и выполняет только дешёвую проверку наличия cookie; проверку сессии делает серверный layout одним запросом `/api/v1/me`.
