# Chrysalis

Веб-менеджер профилей браузера. Интерфейс на Next.js находится в `apps/web`, API на FastAPI — в `apps/api`.

## Локальный запуск

В первом терминале запустите API с Python 3.10 или новее.

```sh
cd apps/api
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m uvicorn chrysalis.main:app --reload
```

Во втором терминале запустите интерфейс с Node.js 20.9 или новее.

```sh
cd apps/web
npm install
npm run dev
```

Интерфейс доступен по адресу `http://localhost:3000`, документация API — по адресу `http://127.0.0.1:8000/docs`. При другом адресе API скопируйте `apps/web/.env.example` в `apps/web/.env.local` и измените `CHRYSALIS_API_URL`.
