# Demo Target Repo

Простое Todo API на FastAPI. Служит "подопытным" репозиторием для [autodev-pipeline](https://github.com/sscarw/autodev-pipeline) — сюда агент пишет код по тикетам из Jira и открывает PR.

## Запуск

```
pip install -r requirements.txt
uvicorn main:app --reload
```

## Эндпоинты

- `GET /todos` — список задач (опциональный параметр `?done=true` / `?done=false` — фильтр по статусу выполнения; без параметра возвращаются все задачи)
- `POST /todos?title=...` — создать задачу. Заголовок обрезается по краям; пустой или состоящий только из пробелов заголовок отклоняется с `400 Bad Request`
- `GET /todos/{id}` — получить задачу
- `PATCH /todos/{id}` — изменить заголовок задачи (тело: `{"title": "..."}`)
- `PUT /todos/{id}/complete` — отметить выполненной
- `DELETE /todos/{id}` — удалить задачу
