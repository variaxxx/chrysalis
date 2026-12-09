# Chrysalis

Веб-менеджер профилей браузера. Интерфейс на Next.js находится в `apps/web`, API на FastAPI — в `apps/api`.

## Локальный запуск

Для локальной разработки запустите PostgreSQL через Docker Compose из корня проекта.

```sh
docker compose up -d --wait postgres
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

## Ядро профилей

`GET /api/profiles?limit=25&offset=0` возвращает `items`, `total`, `limit` и `offset`. По умолчанию выдаются первые 25 профилей в порядке создания. Допустимый `limit` — от 1 до 100.

В `apps/api/app/features` у каждой фичи есть `api/` с маршрутами, схемами, зависимостями и HTTP-обработчиками ошибок, а также `services/` с операциями приложения. Ошибки объявлены в `errors.py` соответствующей фичи.

Фича `profiles` хранит метаданные профилей в PostgreSQL через `repositories/`. Данные сессий Camoufox остаются в каталоге браузера. В фиче `browser` управление процессами и дочерний модуль находятся в `runtime/`, а работа с отпечатком, локалью и вкладками — в `helpers/`. Роутеры получают сервисы через FastAPI `Depends`.

Создайте профиль через `POST /api/profiles` с телом `{"name":"demo"}`. Подставьте UUID из поля `id` ответа вместо `{profile_id}`: `POST /api/profiles/{profile_id}/browser/start` запускает браузер, `GET /api/profiles/{profile_id}/browser` возвращает его состояние, а `POST /api/profiles/{profile_id}/browser/stop` останавливает его. Управление профилями доступно через Swagger UI.

`GET /api/profiles/{profile_id}` возвращает профиль. Через `PATCH` по тому же адресу можно поменять только переданные поля, например `{"name":"work","tags":["team"]}`. Пустой массив `tags` снимает все теги с профиля. `GET /api/profiles/tags` возвращает доступные теги. `DELETE /api/profiles/{profile_id}` удаляет остановленный профиль из реестра, сохраняя его браузерные файлы на диске.

Бэкенд запускает браузер локально. При запуске он определяет географию выхода через внешний IP-сервис. Запускайте один процесс API на каждое хранилище.

`GET /api/profiles/{profile_id}/export` скачивает ZIP остановленного профиля с манифестом и файлами Camoufox. Архив содержит данные входа с сайтов, включая cookies. Настройки прокси и теги в него не входят.

`POST /api/profiles/import` принимает этот ZIP в теле запроса с `Content-Type: application/zip` и возвращает профиль с новым UUID. Если имя занято, передайте другое через `?name=...`. Максимальный размер архива — 2 ГиБ, после распаковки — 8 ГиБ.

`GET /api/profiles/{profile_id}/cookies` скачивает JSON с действующими постоянными cookies остановленного профиля. Параметр `?domain=example.com` ограничивает экспорт доменом и его поддоменами. `POST` по тому же адресу принимает этот JSON и добавляет или заменяет совпадающие cookies.

## Сессии браузера

`GET /api/profiles/{profile_id}/browser` возвращает текущий статус и объект `session`. Список и карточка профиля содержат `browser_status` и `current_session_id`. История доступна по `GET /api/profiles/{profile_id}/sessions?limit=25&offset=0`, в том числе для удалённого профиля.

`requested_at` — время запроса запуска, `started_at` — время готовности браузера, `ended_at` — время завершения. При аварийном перезапуске API помечает незавершённые сессии как `interrupted` и записывает в `ended_at` время обнаружения прерывания. Сессии создаются с первого запуска после миграции.

## Прокси

Управляйте прокси через `POST /api/proxies`, `GET /api/proxies` и `GET`, `PATCH`, `DELETE /api/proxies/{proxy_id}`. При создании укажите `name`, `protocol`, `host` и `port`. Для HTTP, HTTPS и SOCKS5 можно указать `username` и `password`. Для SOCKS4 и SOCKS4a предусмотрен `user_id`. SOCKS5 и SOCKS5h передают доменное имя прокси, SOCKS4 использует локальное разрешение IPv4, а SOCKS4a передаёт доменное имя прокси.

Чтобы назначить прокси, передайте его UUID в поле `proxy_id` при создании или обновлении браузерного профиля. `proxy_id: null` снимает назначение. Привязанный прокси нельзя удалить, пока существуют ссылки из профилей.

`POST /api/proxies/{proxy_id}/check` проверяет выход через прокси и возвращает IP и задержку. География определяется по установленной базе Camoufox. Если записи или базы нет, поле `geo_status` равно `unknown`, а результат подключения остаётся успешным.

## Настройки API

При запуске бэкенд читает `.env` из рабочего каталога (`apps/api` для команд выше). Переменные окружения имеют приоритет над файлом, а параметры из файла — над значениями по умолчанию. После изменения настроек перезапустите API.

| Переменная | По умолчанию | Назначение |
|---|---|---|
| `CHRYSALIS_DATABASE_URL` | Обязательная | URL подключения к PostgreSQL с префиксом `postgresql://` или `postgres://`. |
| `CHRYSALIS_STATE_DIR` | `.chrysalis` | Каталог браузерных данных. Относительные пути считаются от рабочего каталога API. |
| `CHRYSALIS_HEADLESS` | `false` | `true` запускает браузер без окна, `virtual` использует Xvfb на Linux. |
| `CHRYSALIS_RESTORE_TABS` | `true` | Сохраняет и восстанавливает открытые вкладки профиля. |

Использованы части FoxProfile из коммита `530b993` по [лицензии MIT](apps/api/LICENSE.FoxProfile). В этой версии подключён Camoufox.
