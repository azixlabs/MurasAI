# ADR-0004. Один сайт за ATLAS, без CORS; CSRF включён

Статус: Proposed · Дата: 2026-12-14

## Контекст

Сейчас frontend (Vercel) и backend живут на разных доменах. Чтобы cookie работали, выставлено `SameSite=None`, CORS разрешает `https://*.vercel.app` с credentials, CSRF выключен. Это даёт эксплуатируемую утечку данных (AUDIT SEC-01) и ломает серверный middleware (ARC-01).

## Решение

1. Пользователь работает с **одним origin**: `https://app.<домен>`. Reverse proxy ATLAS маршрутизирует:
   - `/api/**`, `/auth/**`, `/login/oauth2/**`, `/logout` → JUPITER;
   - всё остальное → AURORA (Next.js).
2. CORS на JUPITER **выключен** (нет `allowedOriginPatterns`). Если когда-нибудь понадобится внешний клиент — отдельный поддомен API с токенами, отдельный ADR.
3. Cookie сессии: `__Host-MURAS_SESSION; Path=/; Secure; HttpOnly; SameSite=Lax`.
4. **CSRF включён**: Spring Security `CookieCsrfTokenRepository` (cookie `XSRF-TOKEN` без HttpOnly + заголовок `X-XSRF-TOKEN`), обязательный для всех изменяющих методов. Дополнительно проверяются `Origin`/`Sec-Fetch-Site` на изменяющих запросах.
5. Next.js Server Components могут вызывать JUPITER по внутренней сети, пробрасывая cookie пользователя; для таких ответов — `Cache-Control: private, no-store`.
6. Preview-деплои (Vercel и т. п.) не получают доступа к production API. Для превью — отдельное окружение со своими синтетическими данными.

## Немедленная мера (до внедрения ATLAS)

P0-задача: заменить `https://*.vercel.app` на точный список origin'ов production и включить CSRF. Это совместимо с текущим раздельным развёртыванием и закрывает SEC-01.

## Последствия

- Исчезают preflight-запросы → меньше задержка.
- Серверный рендеринг видит cookie сессии → middleware/proxy Next.js работает корректно.
- Локальная разработка: `next dev` с `rewrites` `/api/**` → `http://localhost:8080` (или Compose с nginx), чтобы повторить топологию production.
