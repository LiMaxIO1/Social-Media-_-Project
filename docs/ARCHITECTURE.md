# Архитектура проекта Social Media

Проект реализован как fullstack-приложение: **React (Vite) + Ant Design** на клиенте и **FastAPI** на сервере.
Архитектура на бэкенде сделана в стиле **DDD (Domain-Driven Design)** с разделением на слои:

- **API (Presentation layer)** — HTTP endpoints, валидация входных данных, формирование response DTO.
- **Domain (Application + Domain)** — бизнес-правила, use cases, доменные типы.
- **Infrastructure (Infra)** — SQLAlchemy модели, репозитории, работа с БД и файловым хранилищем.

## 1. Слои и ответственность

### API (app/api)
- Роутеры: `posts`, `friends`, `messages`, `moderation`, `admin`, `profile`.
- Зависимости: `current_active_user` (авторизация), `get_async_session` (доступ к БД).
- API держит только HTTP-детали: query/form/file, статусы, ошибки.

### Domain (app/domains)
Домен разбит на bounded contexts:
- `identity` — пользователи/аутентификация (fastapi-users + JWT).
- `content` — посты, комментарии, репосты.
- `socialgraph` — дружба/заявки в друзья.
- `messaging` — чаты 1-на-1, сообщения.
- `moderation` — репорты постов, статусы, действия модерации.

Domain содержит:
- **schemas / DTO** (Pydantic-модели ответов для API),
- **usecases** (бизнес-операции),
- **types** (простые переносимые структуры).

### Infrastructure (app/infra)
- `infra/db/models` — SQLAlchemy модели таблиц.
- `infra/repositories` — репозитории для доменных операций (friends_repo, post_repo, messages_repo, moderation_repo, interactions_repo и т.д.).
- Слой infra не знает про HTTP, он знает про БД и хранение.

## 2. Поток запроса (на примере «создать пост»)

1) `POST /api/posts` (API)
2) `current_active_user` валидирует JWT и даёт `user`
3) `get_async_session` даёт `session`
4) API вызывает `domain.content.usecases.create_post(...)`
5) usecase использует `SqlPostRepository` (infra) для сохранения поста
6) API формирует `PostCreateResponse`

## 3. Модели доступа и права

- **User**: обычный пользователь.
- **Admin**: пользователь с флагом `is_superuser=True`.
- Права:
  - пользователь может редактировать/удалять **свои** посты и комментарии,
  - админ может модерировать репорты, отключать аккаунты и удалять контент.

## 4. Диаграммы

- Общий обзор: `docs/diagrams/social_media_arch_overview.png`
- Слои бэкенда: `docs/diagrams/social_media_backend_layers.png`
- Навигация UI: `docs/diagrams/social_media_ui_navigation.png`
