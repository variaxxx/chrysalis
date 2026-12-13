# chrysalis Web

Веб-интерфейс на Next.js и HeroUI. Для запуска нужен Node.js 20.9 или новее.

## Разработка

Из корня репозитория выполните:

```sh
cd apps/web
npm ci
npm run dev
```

[Главная страница](http://localhost:3000) · [Галерея HeroUI](http://localhost:3000/demo)

Галерея работает без API. Главная проверяет его доступность по адресу `http://127.0.0.1:8000`. Если API запущен по другому адресу, выполните в `apps/web` команду `cp .env.example .env.local` и задайте `CHRYSALIS_API_URL` в `.env.local`.

## Production-сборка

После установки зависимостей выполните в `apps/web`:

```sh
npm run build
npm run start
```

Если среда запрещает Turbopack открывать служебный локальный порт, соберите приложение командой `npm run build -- --webpack`, затем запустите `npm run start`.

Проверка типов — `npm run typecheck`.
