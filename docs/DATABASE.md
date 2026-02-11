# База данных

Используется **SQLite** (через SQLAlchemy Async). Для разработки это быстрее всего: ноль настройки сервера БД, одна файл-БД, удобно смотреть в SQLiteStudio.

## 1. Таблицы (смысл)

Основные сущности:

- `users` — аккаунт (fastapi-users): email, пароль (hash), флаги активности и роли.
- `profiles` — профиль пользователя: nickname и avatar.
- `posts` — посты, опциональная картинка, опциональный репост (`original_post_id`).
- `comments` — комментарии к постам и ответы на комментарии (`parent_comment_id`).
- `likes` — лайки на пост (уникально: один пользователь — один лайк на пост).
- `friend_requests` — заявки в друзья (pending/accepted/declined).
- `friendships` — дружба как пара пользователей.
- `chats` / `chat_members` — чат 1-на-1 и участники.
- `messages` — сообщения в чате.
- `reports` — репорты постов (модерация), уникально: один репортёр — один репорт на пост.

## 2. Связи (кратко)

- `users 1—1 profiles`
- `users 1—N posts`
- `posts 1—N comments`
- `users 1—N comments`
- `users N—N posts` через `likes`
- `users N—N users` через `friendships`
- `users N—N users` через `friend_requests`
- `users N—N chats` через `chat_members`
- `chats 1—N messages`
- `users 1—N messages` (sender)
- `users 1—N reports`, `posts 1—N reports`

## 3. ER-диаграмма

Файл:
- картинка: `docs/diagrams/social_media_db_erd.png`
- Mermaid (код): `docs/diagrams/social_media_db_erd.mmd`
