# Запуск и проверки

Для запуска нужны Docker и Compose v2. Скопируйте `.env.example` в `.env` и задайте
провайдера и ключ по инструкции ниже. Для стенда с правилами достаточно одной команды
из корня репозитория.

```bash
LANGUAGE_MODEL=none docker compose up -d --build --wait
```

PostgreSQL хранит каталог в именованном томе `catalog`. После проверки
готовности базы dbmate применяет миграции, затем сервис `seed` проверяет
контрольную сумму фида и загружает каталог, справочник, правила допродажи и
синтетические профили покупателей. Повторный запуск с тем же снимком сохраняет
данные. Успешные одноразовые сервисы завершаются с кодом выхода 0.

Откройте витрину по адресу `http://localhost:8080/search`. Верхняя строка принимает текст и голос при включённом распознавании. Карточка ведёт к позиции в каталоге, число вариантов открывает лицензии семейства. Ссылка с параметром `q` открывает тот же запрос. Полный каталог доступен на `/search?view=catalog`, кабинет магазина — на `/staff`.

### Демостенд feat/for-server

В этой рабочей копии витрина занимает порт 8280, внутренний API — 18200. Запуск с подготовленными томами и существующей локальной авторизацией:

```bash
NEEDLE_LOGIN_DIR="$HOME/.codex" LANGUAGE_MODEL=codex LANGUAGE_MODEL_CACHE_NAMESPACE=needle-shopper-fast-v2 \
  docker compose --env-file .local/stand.env -f docker-compose.yml -f .local/compose.verify.yml --profile voice up -d --build --wait
```

Для новой рабочей копии создайте `.env` из `.env.example`, задайте уникальные `COMPOSE_PROJECT_NAME`, `FRONTEND_PORT`, `BACKEND_PORT` и `POSTGRES_PORT`, включите `SPEECH_RECOGNIZER=gigaam`. Запустите ту же команду с `docker compose --profile voice up -d --build --wait` без локальных файлов стенда. Первичная загрузка моделей требует сети.

На локальном стенде кабинет магазина открывается по адресу `http://127.0.0.1:8280/staff`. Кабинет использует API и базу этого стенда.

Документация API доступна на `http://localhost:8000/docs`. Команда ниже проверяет процесс API.

```bash
curl -fsS http://localhost:8000/api/v1/health
```

Одноразовый сервис `encoder` при первом запуске загружает закреплённую
открытую модель в том `model-cache`. Последующие запуски используют локальные
веса и сверяют их SHA-256. Для уже заполненного кэша Hugging Face задайте
`BGE_CACHE` равным абсолютному пути к каталогу `hub`. Сервис `seed` загружает
готовые векторы из репозитория в PostgreSQL и сверяет покрытие каталога.

Для локального импорта в уже мигрированную базу используйте те же сценарии.

```bash
DATABASE_URL=postgresql://needle:needle_local@localhost:55432/needle backend/scripts/import_feed
DATABASE_URL=postgresql://needle:needle_local@localhost:55432/needle backend/scripts/embed
```

Чтобы заменить данные, положите новый `feed/catalog.xml.gz` и его `feed/SHA256SUMS` в каталог
данных. Передайте этот каталог флагом `--data` в `backend/scripts/import_feed` и установите
полученный для него снимок векторов командой `backend/scripts/embed --data` для той же базы.
При запуске Compose положите обновлённый набор данных в `backend/data`, включая соответствующие
снимок обогащения и области задач. Пересоберите контейнер, чтобы бэкенд перечитал индексы.

### OpenAI по API-ключу

Задайте в серверном `.env`:

```dotenv
LANGUAGE_MODEL=openai
LLM=false
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4.1-mini
```

Вставьте ключ проекта OpenAI в `OPENAI_API_KEY`. При необходимости задайте
`OPENAI_MODEL_SMART` для задач уровня SMART. Иначе используется `OPENAI_MODEL`.
Выбирайте модели с поддержкой Chat Completions и структурированного вывода.
Бэкенд отправляет ключ в заголовке `Authorization` только на официальный API OpenAI.
[Документация OpenAI](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)

Примените настройки командой `docker compose up -d --build --wait`.
Для режима правил задайте `LANGUAGE_MODEL=none`. Для `LANGUAGE_MODEL=claude`
используйте `ANTHROPIC_API_KEY`.

На локальной машине можно запустить модель через существующий вход. Контейнер получает только
файл входа в закрытом каталоге в оперативной памяти.

```bash
NEEDLE_LOGIN_DIR="$HOME/.codex" LANGUAGE_MODEL=codex docker compose up -d --build --wait
```

### Как сравнить ответы с моделью и на правилах?

Выполните одинаковый запрос после смены `LANGUAGE_MODEL` в конфигурации стенда. В меню витрины
включите «Как работает поиск», чтобы открыть трассировку результата. Модель читает исходную
формулировку каждого запроса, включая запросы с известным товаром или поставщиком.
Повторный поиск может получить ответы модели из кэша. Когда модель отключена или завершилась ошибкой,
витрина показывает выдачу по правилам с причиной.

Текущий режим возвращает `GET /api/v1/model-status`. Журнал запуска бэкенда содержит событие
`language_tasks`. Источник конкретной выдачи доступен в её трассировке.

## Как открыть стенд по HTTPS на этом компьютере?

Из корня репозитория создайте сертификат для `localhost` и запустите дополнительный сервис. Комплект включает таблицу стоимости и файл демонстрации. Порт привязан к петлевому интерфейсу.

```bash
mkdir -p .local/tls
(umask 077
openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 30 \
  -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1' \
  -keyout .local/tls/localhost.key -out .local/tls/localhost.crt)
docker compose -f docker-compose.yml -f compose.https.yml up --build -d
curl --cacert .local/tls/localhost.crt https://localhost:18443/api/v1/health
```

Откройте [поиск](https://localhost:18443/search) или [аналитику](https://localhost:18443/staff). Браузер попросит подтвердить доверие локальному сертификату. На том же адресе доступны [таблица стоимости](https://localhost:18443/materials/cost-template.xlsx) и [демонстрация](https://localhost:18443/materials/demo.mp4). Для другого порта задайте `HTTPS_PORT`.

## Как воспроизвести обогащение каталога?

Сервис `seed` устанавливает готовый снимок после импорта фида. Он сверяет принадлежность каждой позиции семейству и воспроизводит заявленные характеристики по исходному описанию. Для самостоятельного экспорта укажите `DATABASE_URL` мигрированной базы с загруженным каталогом и выполните команды из `backend/`.

```bash
LANGUAGE_MODEL=none uv run --frozen python -m app.enrich --data data
uv run --frozen python -m app.seed enrichment --data data
```

Экспорт пишет `data/enrichment/catalog-v1.json.gz`. Уже обработанные семейства пропускаются. При повторной установке той же версии загрузчик сообщает об этом и сохраняет данные. [Проверка снимка](evidence.md#e32-что-дало-обогащение-позиций)

## Как посмотреть сравнение на синтетических сессиях?

Основной стенд сам готовит синтетический журнал при запуске. Чтобы повторить установку когорты вручную, выполните:

```bash
docker compose exec -T backend python -m app.simulate_traffic
```

В локальном кабинете команды выберите «Синтетические данные». Таблица показывает оба движка за выбранный период. Повторный запуск с тем же именем когорты сохраняет прежние записи. Для отдельного набора сессий укажите `--cohort` с новым именем.

В разделе «Предложения аналитика» нажмите «Проверить неудачные запросы». Выберите предложение, которое хотите проверить, и сравните выдачу до и после. После «Принять» ссылка откроет тот же запрос с обновлённым словарём. Принятое решение сохраняется в PostgreSQL и сразу действует в поиске. Отклонённое предложение закрывается без изменения словаря.

## Как разрабатывать без Docker?

Нужны Node.js 22.18+ или поддерживаемая более новая версия и npm.

```bash
cd frontend
npm ci
npm run dev
```

Адрес покажет Vite при запуске. Бэкенд без Docker, из корня:

```bash
cd backend
uv sync                      # группы dev и llm; без SDK LLM: uv sync --no-group llm
uv run uvicorn app.main:create_app --factory --reload
```

## Какие переменные читает бэкенд?

Провайдер выбирается конфигурацией бэкенда. При запуске напрямую через uv передайте переменные окружения.

| Переменная | По умолчанию | Что задаёт |
|---|---|---|
| `DECISION_MODEL` | `lexical` | `lexical` — офлайн-замена; `system_one` — HTTP-модель по контракту `/v1/systemone` |
| `DECISION_MODEL_URL` | `https://api.typesafe.ai` | Адрес модели для `system_one`, например локальный `laya-serve` |
| `DECISION_MODEL_API_KEY` | пусто | Ключ для `system_one`; без него заголовок `Authorization` не отправляется |
| `DECISION_MODEL_TIMEOUT_S` | `10` | Таймаут запроса к модели, секунды |
| `LANGUAGE_MODEL` | `codex` | Провайдер модели или `none` для правил |
| `OPENAI_API_KEY` | пусто | Ключ проекта OpenAI. Обязателен в режиме `openai` |
| `OPENAI_MODEL` | `gpt-4.1-mini` | Модель OpenAI для задач уровня FAST |
| `OPENAI_MODEL_SMART` | значение `OPENAI_MODEL` | Модель OpenAI для задач уровня SMART |
| `ANTHROPIC_API_KEY` | пусто | Ключ Claude для сервера с `LANGUAGE_MODEL=claude` |
| `LANGUAGE_MODEL_CACHE_ONLY` | `false` | При `true` задачи читают сохранённые ответы выбранной модели. При промахе кэша работают доменные правила. Обращений к провайдеру нет |
| `LANGUAGE_MODEL_CACHE_NAMESPACE` | пусто | Отдельное пространство кэша для измерения без удаления сохранённых ответов |
| `LANGUAGE_MODEL_TIMEOUT_S` | `30` с | Предел ожидания вызова модели |
| `MODEL_SEARCH_DEADLINE_S` | `45` с | Общий бюджет модельной части поиска. Если истекает, возвращается результат правил |
| `BACKEND_PORT` | `8000` | Порт бэкенда на хосте в Compose |
| `LLM` | `true` в Compose | Включает SDK для режимов `codex` и `claude` при сборке образа |
| `TAG` | `latest` | Тег образов Compose и bake |

Неизвестное значение останавливает запуск с ошибкой, где названа переменная и допустимые значения.

## Как проверить фронтенд и презентацию?

Из корня, каждую команду отдельно:

```bash
(cd frontend && npm run verify)
(cd presentation && npm ci && npm run build)
```

## Как проверить бэкенд?

Нужен [uv](https://docs.astral.sh/uv/). Из корня:

```bash
cd backend
uv sync
uv run ruff check .
uv run ruff format --check .
uv run mypy .
uv run pytest tests/unit
uv run pytest tests/integration
```

`tests/unit` работает без базы и сети; `tests/integration` требует локальную инфраструктуру
(PostgreSQL, запущенный стенд). `uv run pytest` запускает обе группы. Число процессов pytest-xdist
зависит от размера набора: маленький идёт в один процесс.

Тесты адаптера Claude подменяют вызов SDK и не ходят в сеть. Реальный вызов требует
`ANTHROPIC_API_KEY` или вход в Claude Code и расходует оплату.

## Что делать, если не запускается?

| Симптом | Что проверить |
|---|---|
| Порт 8080 занят | Задайте свободный `FRONTEND_PORT` в `.env` |
| Порт 8000 занят | Задайте свободный `BACKEND_PORT` в `.env` |
| Ошибка состояния API | `docker compose ps backend` и `docker compose logs backend`; затем `API_UPSTREAM` |
| `ConfigError` при старте бэкенда | Значение переменной из сообщения; допустимые перечислены там же |
| `LANGUAGE_MODEL=claude needs package` | Образ собран без SDK: пересоберите с `LLM=true` |
| `No such image` при `docker compose up` | Образы не собраны: `docker buildx bake` с теми же `COMPOSE_PROJECT_NAME` и `TAG` |
| Зависимости не скачиваются | Доступ к реестрам npm и Docker во время сборки |

---

<sub>[Оглавление документации](README.md) · [README проекта](../README.md)</sub>

На ветке `feat/for-server` переменная `CODEX_MODEL` выбирает модель для проверки выдачи. По умолчанию используется `gpt-6.2-sol`, reasoning effort `medium`, service tier `priority`. Для смены модели пересоздайте backend с новым значением переменной.
