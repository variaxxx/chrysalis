# Chrysalis

Веб-менеджер профилей браузера. Интерфейс на Next.js находится в `apps/web`, API на FastAPI — в `apps/api`.

## Локальный запуск

Для API нужна база PostgreSQL и пользователь с правом создавать таблицы в её схеме. Для локальной разработки можно запустить PostgreSQL через Docker.

```sh
docker run -d --name chrysalis-postgres \
  -p 127.0.0.1:5432:5432 \
  -e POSTGRES_USER=chrysalis \
  -e POSTGRES_PASSWORD=chrysalis \
  -e POSTGRES_DB=chrysalis \
  -v chrysalis-postgres:/var/lib/postgresql/data \
  postgres:17
```

Укажите адрес базы в `apps/api/.env`. В примере уже настроено подключение к контейнеру выше. Миграции Alembic нужно применять перед первым запуском и после обновлений схемы.

```sh
cd apps/api
cp -n .env.example .env
uv sync
uv run alembic upgrade head
uv run python -m camoufox fetch
uv run uvicorn app.main:app --reload
```

Во втором терминале запустите интерфейс с Node.js 20.9 или новее.

```sh
cd apps/web
npm install
npm run dev
```

Интерфейс доступен по адресу `http://localhost:3000`, документация API — по адресу `http://127.0.0.1:8000/docs`. При другом адресе API скопируйте `apps/web/.env.example` в `apps/web/.env.local` и измените `CHRYSALIS_API_URL`.
