# ADR-0009. Развёртывание: Docker Compose на VM для pilot, Kubernetes — по необходимости

Статус: Proposed · Дата: 2026-12-14

## Контекст

Пилот — один колледж (≈1–3 тыс. пользователей, пик ≈ 10–30 RPS по оценке PERFORMANCE.md). Команда не имеет выделенной группы эксплуатации Kubernetes. Требования к размещению данных в Кыргызстане ещё не определены юридически.

## Решение

- **Local**: `docker compose` — aurora, jupiter, postgres, redis, keycloak, minio, mailpit; опционально prometheus/grafana.
- **Pilot**: 2–3 VM у провайдера, выбранного с учётом требований к размещению данных:
  - VM-1 (edge+app): ATLAS (Caddy или nginx, TLS), AURORA, JUPITER, Keycloak, Redis;
  - VM-2 (data): PostgreSQL 16+ (WAL-архив в объектное хранилище, PITR), отдельный диск;
  - Object Storage: S3-совместимый сервис провайдера или MinIO на отдельной VM.
  - Мониторинг: Prometheus + Grafana + Loki (на VM-1 или отдельной небольшой VM).
  - PostgreSQL и Redis доступны только из приватной сети.
- **Scaled**: балансировщик, ≥2 экземпляра AURORA и JUPITER, отдельные воркеры MERCURY, PostgreSQL HA (Patroni или управляемый сервис) + read replica для отчётов, Redis с репликой/Sentinel, отдельный AI-gateway при необходимости.
- **National**: проектируется только после реальных метрик пилота, требований государства и наличия команды эксплуатации; Kubernetes рассматривается здесь.
- IaC: Terraform (или OpenTofu) для VM/сети, Ansible или cloud-init для конфигурации; Compose-файлы в репозитории.
- CI/CD: GitHub Actions → образы в реестр → деплой по тегу; rolling-перезапуск JUPITER за балансировщиком; откат — предыдущий тег образа.
- Миграции БД совместимы с одновременной работой старой и новой версии (expand → migrate → contract), см. DATABASE_DESIGN.md.

## Последствия

Минимальная операционная сложность на старте; путь к масштабированию сохраняется, потому что приложения stateless (сессии в Redis, файлы в S3).
