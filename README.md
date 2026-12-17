## Локальный запуск

1. Скопируйте `.env.example` в `.env.local` командой `cp .env.example .env.local` (в PowerShell — `Copy-Item .env.example .env.local`).
2. Запустите PostgreSQL и создайте базу и пользователя с правами на неё. В `.env.local` задайте случайный `SECRET_KEY`, заполните `DB_NAME`, `DB_USER` и `DB_PASSWORD`. Для локального PostgreSQL укажите `DB_HOST=127.0.0.1` и `DB_PORT=5432`.
3. Для Redis и MailDev укажите `REDIS_HOST=127.0.0.1`, `REDIS_PORT=6379`, `EMAIL_HOST=127.0.0.1`, `EMAIL_PORT=1025`. Для Centrifugo укажите `CENTRIFUGE_API_URL=http://127.0.0.1:8005/api`. Создайте `config.json` и заполните ключи в `.env.local` по инструкции ниже.
4. Запустите вспомогательные сервисы: `sudo docker compose --env-file .env.local up -d redis centrifugo maildev`. Если Compose требует `.env.docker`, создайте его из `.env.example`, как в следующем разделе.
5. `python -m venv venv` (Python 3.13).
6. `source venv/bin/activate` (в PowerShell — `.\venv\Scripts\Activate.ps1`).
7. `pip install -r requirements.txt`
8. `python manage.py migrate`
9. В двух отдельных терминалах с активированным окружением запустите `celery -A application.celery:app worker -l INFO` и `celery -A application.celery:app beat -l INFO`.
10. `python manage.py runserver`. Сайт откроется на <http://127.0.0.1:8000>.

## Запуск через Docker

1. Скопируйте `.env.example` в `.env.docker` командой `cp .env.example .env.docker` (в PowerShell — `Copy-Item .env.example .env.docker`).
2. В `.env.docker` задайте случайный `SECRET_KEY`, укажите `DB_HOST=db` и `DB_PORT=5432`. Заполните `POSTGRES_DB`, `POSTGRES_USER` и `POSTGRES_PASSWORD` и укажите те же значения в `DB_NAME`, `DB_USER` и `DB_PASSWORD` соответственно.
3. Укажите `REDIS_HOST=redis`, `REDIS_PORT=6379`, `CENTRIFUGE_API_URL=http://centrifugo:8000/api`, `EMAIL_HOST=maildev`, `EMAIL_PORT=1025` и `DEFAULT_FROM_EMAIL=test@test.local`.
4. Создайте `config.json` и заполните ключи в `.env.docker` по инструкции ниже.
5. `sudo docker compose up -d --build`
6. `sudo docker compose exec web python manage.py migrate`. Сайт откроется на <http://127.0.0.1:8000>.

## Конфигурация Centrifugo

1. При первом запуске откройте терминал в папке с `docker-compose.yaml`. На Windows и macOS запустите Docker Desktop. Выполните команду для своей системы:

   **Linux**

   ```bash
   sudo docker run --rm -v "$PWD:/centrifugo" centrifugo/centrifugo:v6 centrifugo genconfig
   ```

   **macOS**

   ```bash
   docker run --rm -v "$PWD:/centrifugo" centrifugo/centrifugo:v6 centrifugo genconfig
   ```

   **Windows (PowerShell)**

   ```powershell
   docker run --rm -v "${PWD}:/centrifugo" centrifugo/centrifugo:v6 centrifugo genconfig
   ```
   
   Файл `config.json` появится рядом с `docker-compose.yaml`.
2. В объекте `client` задайте `allowed_origins` со значением `["http://127.0.0.1:8000", "http://localhost:8000"]`. На верхнем уровне файла добавьте поле `"channel": {"namespaces": [{"name": "cards", "allow_subscribe_for_client": true, "allow_subscribe_for_anonymous": true}]}`.
3. Из созданного файла скопируйте значение `client.token.hmac_secret_key` в `CENTRIFUGE_HMAC_SECRET`, а `http_api.key` — в `CENTRIFUGE_API_KEY` выбранного env-файла. В репозитории хранится только шаблон `.env.example`; рабочие ключи и пароли остаются локально.

## Создание суперпользователя

`python manage.py createsuperuser`

В Docker: `sudo docker compose exec web python manage.py createsuperuser`

## Заполнение БД

`python manage.py fill_db 10001`

В Docker: `sudo docker compose exec web python manage.py fill_db 10001`

## База данных

В качестве БД используется PostgreSQL.

## Авторизация и профиль
* Регистрация, вход и выход (`/signup/`, `/login/`, `/logout/`). После входа редирект на страницу из `?next=`.
* Страница `/profile/`: смена email, username, nickname и аватара. Аватары хранятся в `media/avatars/`.

## Вопросы и ответы
* Создание вопроса `/ask/` (до 3 тегов) и добавление ответа на странице вопроса доступны только авторизованным.
* После добавления ответа редирект на нужную страницу пагинации с прокруткой к ответу.
* Поиск по вопросам: `/search/?query=...`.

## AJAX
* Лайк и дизлайк вопросов и ответов без перезагрузки страницы. Один пользователь имеет один голос, повторный клик снимает голос, а клик по противоположной кнопке меняет его.
* Отметка «лучший ответ» чекбоксом доступна только автору вопроса.

## Письма

Когда другой пользователь отвечает на вопрос, автору с указанным email приходит уведомление. При локальной разработке письма можно посмотреть в MailDev: <http://127.0.0.1:1080>.
