# Инструкция запуска (Docker Compose)

## 1. Требования
- Docker + Docker Compose
- (опционально) SQLiteStudio для просмотра БД

## 2. Конфигурация
В корне есть `.env` и `.env.example`.

Ключевые переменные:
- `DATABASE_URL` — строка подключения SQLite (по умолчанию в volume `/data/app.db`)
- `SECRET` — секрет для JWT
- `ADMIN_EMAIL`, `ADMIN_PASSWORD` — учётка администратора (создаётся на старте)

## 3. Запуск
Из корня проекта:

```bash
docker compose up --build
```

Откроется:
- Frontend: http://localhost:5173
- Backend (docs): http://localhost:8000/docs

## 4. Запуск тестов pytest (smoke)
Тесты запускаются внутри контейнера backend, и **не трогают volume** — они используют отдельную SQLite в `/tmp`.

```bash
docker compose exec backend pytest -q
```

Тесты покрывают:
- регистрация/логин/`/users/me`
- CRUD поста (create/update/delete)
- комментарии
- дружба (заявка → принятие → лента друзей)
- репорт поста → просмотр админом → resolve
