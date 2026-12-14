# ADR-0002. Muras ID (ORION): Keycloak как Identity Provider + BFF-сессия в Jupiter

Статус: Proposed · Дата: 2026-12-14

## Контекст

Сейчас вход — собственная форма email+пароль, BCrypt, сессия Tomcat в памяти, одна роль `ROLE_USER`, нет MFA, нет rate limiting, нет ротации сессии (AUDIT: SEC-03, SEC-06…SEC-10). Требования брифа: OWASP ASVS L2, NIST SP 800-63B, Passkeys/WebAuthn, TOTP, recovery codes, OIDC/SSO, step-up, управление сессиями, обязательная MFA для привилегированных ролей, Argon2id, проверка скомпрометированных паролей, миграция BCrypt. Свой OAuth/OIDC-протокол запрещён.

## Варианты

### A. Spring Security + Spring Session (Redis), всё внутри Jupiter

| Критерий | Оценка |
|---|---|
| Безопасность | Хорошая основа, но MFA, recovery codes, enrollment WebAuthn, восстановление аккаунта, блокировки, управление сессиями — **наш собственный код** в самой чувствительной зоне |
| WebAuthn | Spring Security 6.4+ содержит поддержку passkeys; UX регистрации/управления ключами пишем сами |
| OIDC/SSO | Для роли IdP нужен ещё Spring Authorization Server — фактически собственный IdP |
| Эксплуатация | Нет нового сервиса — дешевле всего в эксплуатации |
| Интеграции | Федерация с внешними IdP (Google Workspace колледжа, будущий государственный IdP) — вручную |
| Миграция | Тривиальная (BCrypt уже здесь) |

### B. Keycloak как отдельный IdP, Jupiter — OIDC-клиент (BFF)

| Критерий | Оценка |
|---|---|
| Безопасность | Зрелый открытый IdP: brute-force detection, политики паролей, MFA-потоки, required actions, step-up через ACR/LoA, события входа |
| WebAuthn | Встроены WebAuthn и passwordless passkeys, TOTP, recovery codes |
| OIDC/SSO | Это его основная функция; identity brokering (SAML/OIDC) для будущих интеграций |
| Пароли | Argon2 — алгоритм по умолчанию в современных версиях; политики, история, blacklist |
| Эксплуатация | +1 JVM-сервис и его схема/БД, обновления, бэкап, мониторинг. Около 1 vCPU / 1–2 ГБ RAM на пилоте |
| Миграция | Сейчас в системе только демо-аккаунт — реальных хешей для миграции нет. Для будущих импортов: принудительный сброс пароля по приглашению или SPI-провайдер BCrypt-хешей с переходом на Argon2 при первом входе |

## Решение

**Вариант B.** Keycloak (ORION) отвечает только за **аутентификацию** (кто это). **Авторизация** (что ему можно в какой организации) остаётся в Jupiter, в модуле `access`, на основе memberships. Роли Keycloak не используются как источник прав на учебные данные.

Схема (Backend-for-Frontend):

1. Браузер открывает `https://app.<домен>/` — ATLAS отдаёт AURORA; `/api/**` и `/auth/**` — проксирует в JUPITER (ADR-0004).
2. JUPITER (Spring Security `oauth2Login`, Authorization Code + PKCE, confidential client) перенаправляет на Keycloak.
3. После входа JUPITER хранит access/refresh/id-токены **на сервере** в Spring Session (Redis). Браузер получает только cookie `__Host-MURAS_SESSION` (`HttpOnly; Secure; SameSite=Lax; Path=/`).
4. На каждый запрос JUPITER строит `MurasPrincipal { userId, activeMembershipId, organizationId, tenantId, roles, permissions, authTime, acr }` из сессии и таблиц `access`.
5. Step-up: операции с повышенным риском (изменение официальных оценок после закрытия периода, выдача ролей, экспорт, аварийный доступ) требуют `acr` уровня MFA и `auth_time` не старше 15 минут; иначе — повторная аутентификация с `prompt=login`/`acr_values`.
6. Выход: локальная инвалидация сессии + RP-initiated logout в Keycloak; back-channel logout для отзыва сессий из Security Center.

Параметры (начальные, уточняются в SECURITY.md):

- Сессия JUPITER: idle 30 мин, absolute 12 ч; для привилегированных ролей — idle 15 мин, absolute 8 ч.
- MFA обязательна для: DIRECTOR, RECTOR, DEAN, INSTITUTION_ADMIN, REGISTRAR, REGIONAL_ANALYST, GOVERNMENT_ANALYST, PLATFORM_ADMIN, SECURITY_ADMIN, AUDITOR. Для учителей — обязательна в Phase 2+, если учреждение не отключило явно.
- Регистрация: самостоятельная регистрация отключена; аккаунты создаются **приглашениями** учреждения. Роль администратора невозможно получить при регистрации.
- Проверка скомпрометированных паролей: Keycloak password policy + k-anonymity запрос к сервису типа HIBP через собственное расширение **только** при наличии согласованного правового основания; иначе — локальный blacklist.

## Последствия

- Docker Compose (local и pilot) получает сервис `keycloak` с отдельной БД/схемой.
- Realm, клиенты, политики описываются кодом (realm export в репозитории без секретов; секреты — через переменные окружения/secret store).
- Frontend никогда не видит токены; `localStorage` для сессии не используется.
- При отказе Keycloak работают уже открытые сессии; новый вход невозможен — отражено в runbook.
- Если эксплуатационные затраты на Keycloak окажутся неприемлемыми для пилота, допустим временный вариант A только для одного учреждения без SSO, но с теми же контрактами `MurasPrincipal` — решение оформляется отдельным ADR.
