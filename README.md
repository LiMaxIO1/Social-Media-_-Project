# Social Media (Course Project)



## Open:
- Frontend: http://localhost:5173
- API docs:  http://localhost:8000/api/docs



Core social features:
- Repost with comment (supported by `original_post_id`, exposed in UI)
- Likes:
  - `POST /api/posts/{post_id}/like`
  - `DELETE /api/posts/{post_id}/like`
- Comments:
  - `GET /api/posts/{post_id}/comments`
  - `POST /api/posts/{post_id}/comments?text=...`
  - `DELETE /api/posts/comments/{comment_id}` (author or admin)
- Post feeds:
  - `original_post` (minimal nested original)
  - `like_count`, `comment_count`, `liked_by_me`

Frontend:
- **All posts**: Like / Comments / Repost / Report
- **Friends feed**: Like / Repost (+ shows original block for reposts)

## Setup
```bash
copy .env.example .env
docker compose up --build
```

Open:
- Frontend: http://localhost:5173
- API docs:  http://localhost:8000/api/docs

If you upgraded from previous stages:
- Recommended: `docker compose down -v` then `docker compose up --build`

## Документация

- Архитектура: `docs/ARCHITECTURE.md`
- База данных: `docs/DATABASE.md`
- Запуск и тесты: `docs/RUN.md`


## Тесты (pytest)

```bash
docker compose exec backend pytest -q
```
