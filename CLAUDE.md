# CLAUDE.md — MurasAI (frontend, AURORA)

Часть платформы **MurasAI ENGP** (Education Network & Governance Platform). Backend — репозиторий `Muras_Server` (JUPITER).

**Документация платформы целиком — в `docs/` этого репозитория. Перед любой работой прочитайте `docs/PROGRESS.md`.**

## Стек

Next.js 16 (App Router, Turbopack), React 19, TypeScript strict, Tailwind CSS 4, shadcn/ui (Radix), lucide-react, recharts. Node 20+.

## Команды

```bash
npm ci
npm run dev            # http://localhost:3000, backend: NEXT_PUBLIC_API_URL (по умолчанию http://localhost:8080)
npx tsc --noEmit       # сейчас падает: см. AUDIT QA-02
npm run lint           # сейчас падает: см. AUDIT QA-03
npm run build
npm audit --omit=dev
```

## Структура (текущая)

- `src/app/(auth)/login` — вход; `src/app/(dashboard)/*` — страницы (все клиентские).
- `src/lib/api.ts` — вызовы backend (fetch, `credentials: "include"`).
- `src/middleware.ts` — проверка сессии через backend `/api/auth/me` (устарело в Next 16 → `proxy.ts`).
- `src/context/*` — тема, язык (`localStorage`), пользователь.
- `src/locales.ts` — словари `en`/`ru`/`kg` (кыргызский; целевой код — `ky`).
- `src/components/ui/page-shell.tsx` — используемые примитивы; `src/components/ui/sidebar.tsx` и связанные — мёртвый код.

Целевая структура — `docs/adr/0008-frontend-architecture.md`.

## Важно знать

- Большинство экранов показывают **захардкоженные демо-значения** (AUDIT MOCK-02). Не выдавайте их за реальные данные; новые экраны — только с реальным API или честным пустым состоянием.
- AI-чат сломан: вызывает несуществующий `/api/chat` на origin frontend (MOCK-01).
- Сессия — cookie backend; **никогда** не хранить токены/ID сессии в `localStorage`.

## Правила разработки

- Работа по фазам `docs/ROADMAP.md`; задачи — `docs/BACKLOG.md`.
- Перед этапом: изучить код, зависимости, риски, короткий план. После: build, tsc, lint, тесты; обновить docs, BACKLOG, PROGRESS (изменённые файлы, проверки, нерешённое).
- Решения — в ADR (`docs/adr/`).
- Не удалять данные, не делать разрушительных миграций, не публиковать приложение и не отправлять конфиденциальные данные сторонним сервисам без подтверждения владельца.
- Не утверждать, что проверки прошли, если они не запускались.
- Не создавать пустые страницы, изображающие работающую функциональность; не генерировать фиктивные результаты.
- Только синтетические данные вне production.
- Не добавлять зависимости без оценки размера bundle и необходимости.
- Доступность WCAG 2.2 AA, три языка (`ky`, `ru`, `en`), mobile-first.
- Не позиционировать продукт как официально принятую государством систему; не выдумывать публичные API государственных систем.
