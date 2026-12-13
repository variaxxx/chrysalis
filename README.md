# chrysalis

Веб-менеджер профилей браузера. Интерфейс на Next.js находится в `apps/web`, API на FastAPI — в `apps/api`.

## Локальный запуск

Перед первым запуском создайте `.env` в корне проекта для Compose или
`apps/api/.env` для нативного запуска. Задайте логин администратора в
`CHRYSALIS_AUTH_USERNAME`.

Из корня проекта сгенерируйте Argon2id-хеш пароля. Утилита дважды запрашивает
пароль со скрытым вводом. Скопируйте вывод в `CHRYSALIS_AUTH_PASSWORD_HASH`
и заключите значение в одинарные кавычки, чтобы сохранить символы `$`.

```sh
uv run --project apps/api python -m app.features.auth.hash_password
```

Сгенерируйте JWT-секрет из 32 случайных байт и скопируйте вывод в
`CHRYSALIS_AUTH_JWT_SECRET`. Секрет состоит из букв, цифр, `-` и `_`,
поэтому его можно вставить в `.env` без кавычек.

```sh
python3 -c 'from secrets import token_urlsafe; print(token_urlsafe(32))'
```

Замену логина, хеша пароля или ключа примените перезапуском API.
После этого потребуется повторный вход.

На macOS и Linux запустите из корня проекта:

```sh
docker compose up --build
```

Compose ждёт готовности PostgreSQL, применяет миграции Alembic и запускает API на `http://127.0.0.1:8000`. Образ собирается под архитектуру хоста, включая Apple Silicon. При сборке скачивается [Camoufox 158.0.1-beta.41](https://github.com/daijro/camoufox/releases/expanded_assets/v158.0.1-beta.41).

Compose использует том БД `chrysalis-postgres` и каталог профилей `apps/api/.chrysalis`. Для подключения другого каталога задайте абсолютный путь в `CHRYSALIS_STATE_MOUNT` перед запуском. Режим Compose по умолчанию — `xvnc`.

### Нативный запуск на Linux

На Debian 12 установите системные зависимости и поднимите только PostgreSQL:

```sh
sudo apt install ca-certificates fonts-dejavu-core libasound2 libdbus-glib-1-2 \
  libgtk-3-0 libx11-xcb1 libxt6 openbox tigervnc-standalone-server \
  x11-utils xauth xfonts-base xvfb
docker compose up -d --wait postgres
```

```sh
cd apps/api
cp -n .env.example .env
uv sync --locked
uv run alembic upgrade head
uv run python -m camoufox fetch
CHRYSALIS_HEADLESS=xvnc uv run uvicorn app.main:app --workers 1 --no-proxy-headers
```

Для запуска с той же версией Camoufox распакуйте архив для своей архитектуры по ссылке выше и укажите полный путь к исполняемому файлу в `CAMOUFOX_EXECUTABLE_PATH`.

### Интерфейс Next.js

Во втором терминале запустите интерфейс с Node.js 20.9 или новее.

```sh
cd apps/web
npm install
npm run dev
```

Интерфейс доступен по адресу `http://localhost:3000`, документация API — по адресу `http://127.0.0.1:8000/docs`. При другом адресе API скопируйте `apps/web/.env.example` в `apps/web/.env.local` и измените `CHRYSALIS_API_URL`.

Галерея компонентов HeroUI доступна по адресу `http://localhost:3000/demo` и работает без запуска API.

## Авторизация API

Вызовите `POST /api/auth/login` с JSON-полями `username` и `password`.
Передавайте полученный `access_token` в заголовке `Authorization: Bearer <access_token>`
во всех прикладных запросах. В Swagger UI вставьте access-токен в поле **Authorize**.

Когда access-токен истечёт, отправьте `{"refresh_token":"..."}` в
`POST /api/auth/refresh` и сохраните оба новых токена. Использованный
refresh-токен сразу перестаёт действовать. Сессия действует семь дней с момента
входа. `POST /api/auth/logout` принимает тот же формат JSON и завершает сессию.

## Ядро профилей

`GET /api/profiles?limit=25&offset=0` возвращает `items`, `total`, `limit` и `offset`. По умолчанию выдаются первые 25 профилей в порядке создания. Допустимый `limit` — от 1 до 100.

В `apps/api/app/features` у каждой фичи есть `api/` с маршрутами, схемами, зависимостями и HTTP-обработчиками ошибок, а также `services/` с операциями приложения. Ошибки объявлены в `errors.py` соответствующей фичи.

Фича `profiles` хранит метаданные профилей в PostgreSQL через `repositories/`. Данные сессий Camoufox остаются в каталоге браузера. В фиче `browser` управление процессами и дочерний модуль находятся в `runtime/`, а работа с отпечатком, локалью и вкладками — в `helpers/`. Dishka собирает сервисы из `providers.py` каждой фичи. Репозитории открывают SQLAlchemy-сессии на время своих операций.

Создайте профиль через `POST /api/profiles` с телом `{"name":"demo"}`. Подставьте UUID из поля `id` ответа вместо `{profile_id}`: `POST /api/profiles/{profile_id}/browser/start` запускает браузер, `GET /api/profiles/{profile_id}/browser` возвращает его состояние, а `POST /api/profiles/{profile_id}/browser/stop` останавливает его. Управление профилями доступно через Swagger UI.

`GET /api/profiles/{profile_id}` возвращает профиль. Через `PATCH` по тому же адресу можно поменять только переданные поля, например `{"name":"work","tags":["team"]}`. Пустой массив `tags` снимает все теги с профиля. `GET /api/profiles/tags` возвращает доступные теги. `DELETE /api/profiles/{profile_id}` удаляет остановленный профиль из реестра и безвозвратно очищает его браузерные файлы, включая cookies. История сессий сохраняется.

Для очистки файлов ранее удалённых профилей запустите из `apps/api` команду
`uv run python -m app.features.profiles.purge_deleted`. По умолчанию она
показывает список профилей. Для удаления файлов добавьте `--apply`. Этой же
командой можно повторить очистку после сбоя. Перед запуском укажите настройки
БД и каталога данных того же экземпляра API. В Compose используйте
`docker compose exec api python -m app.features.profiles.purge_deleted`
с теми же аргументами.

Бэкенд запускает браузер локально. При запуске он определяет географию выхода через внешний IP-сервис. Запускайте один процесс API на каждое хранилище.

`GET /api/profiles/{profile_id}/export` скачивает ZIP остановленного профиля с манифестом и файлами Camoufox. Архив содержит данные входа с сайтов, включая cookies. Настройки прокси и теги в него не входят.

`POST /api/profiles/import` принимает этот ZIP в теле запроса с `Content-Type: application/zip` и возвращает профиль с новым UUID. Если имя занято, передайте другое через `?name=...`. Максимальный размер архива — 2 ГиБ, после распаковки — 8 ГиБ. Временные ZIP хранятся в
`archive-tmp` внутри `CHRYSALIS_STATE_DIR`. Оставляйте место на этом томе
одновременно для загруженного ZIP и распакованных данных. При нехватке
места API возвращает `507`.

`GET /api/profiles/{profile_id}/cookies` скачивает JSON с действующими постоянными cookies остановленного профиля. Параметр `?domain=example.com` ограничивает экспорт доменом и его поддоменами. `POST` по тому же адресу принимает этот JSON и добавляет или заменяет совпадающие cookies.

## Сессии браузера

`GET /api/profiles/{profile_id}/browser` возвращает текущий статус и объект `session`. Список и карточка профиля содержат `browser_status` и `current_session_id`. История доступна по `GET /api/profiles/{profile_id}/sessions?limit=25&offset=0`, в том числе для удалённого профиля.

`requested_at` — время запроса запуска, `started_at` — время готовности браузера, `ended_at` — время завершения. При аварийном перезапуске API помечает незавершённые сессии как `interrupted` и записывает в `ended_at` время обнаружения прерывания. Сессии создаются с первого запуска после миграции.

### Поток TigerVNC

При запуске в режиме `xvnc` каждый профиль получает собственный дисплей с разрешением 1280×720. В состоянии `running` ответ `GET /api/profiles/{profile_id}/browser` содержит путь WebSocket в `stream_url`. Для подключения используйте `connection_url`. Viewer убирает фрагмент из URL и передаёт билет в WebSocket subprotocol как `chrysalis.<билет>` вместе с `binary`. Билет даёт 60 секунд на подключение. Если он истёк, снова запросите статус браузера и вставьте свежую ссылку. Открытый поток закрывается при истечении access-токена, на основе которого выдан билет, или после завершения сессии входа.

В веб-интерфейсе запустите профиль и нажмите **Open browser**. Viewer открывается по адресу `/profiles/{id}/browser` и получает билет автоматически. Для другого адреса веб-интерфейса добавьте его точный origin в `CHRYSALIS_WS_ORIGINS` и перезапустите API.

Для ручной проверки можно поднять отдельный статический viewer из корня проекта.

```sh
viewer_dir=$(mktemp -d)
git clone --depth 1 --branch v1.6.0 https://github.com/novnc/noVNC.git "$viewer_dir/novnc"
cp tools/xvnc/viewer.html "$viewer_dir/viewer.html"
python3 -m http.server 8080 --bind 127.0.0.1 --directory "$viewer_dir"
```

Откройте `http://127.0.0.1:8080/viewer.html` и вставьте `connection_url` активной сессии целиком.

По умолчанию доступны два слота. Сессии в состояниях `starting`, `running` и `stopping` занимают слот. Повторный запуск профиля возвращает его активную сессию. При заполнении всех слотов запуск другого профиля возвращает `409` до завершения очистки. Частота обновлений TigerVNC ограничена 30 в секунду.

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
| `CHRYSALIS_HEADLESS` | `false` | `true` запускает браузер без окна, `false` открывает окно на текущем дисплее, `virtual` использует Xvfb, `xvnc` передаёт окно через TigerVNC на Linux. |
| `CHRYSALIS_XVNC_MAX_SESSIONS` | `2` | Максимум активных сессий TigerVNC. |
| `CHRYSALIS_RESTORE_TABS` | `true` | Сохраняет и восстанавливает открытые вкладки профиля. |
| `CHRYSALIS_CORS_ORIGINS` | `["http://localhost:3000"]` | Глобальный список HTTP CORS origins в формате JSON-массива. |
| `CHRYSALIS_WS_ORIGINS` | `["http://localhost:3000","http://127.0.0.1:3000","http://127.0.0.1:8080"]` | JSON-массив дополнительных разрешённых origins для WebSocket. Origin самого API разрешён, адрес WebSocket остаётся loopback. |

В обоих списках указывайте точные origins, включая порт, если он нестандартный.
Используйте `[]`, чтобы убрать дополнительные origins.
