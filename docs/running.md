# Запуск и проверки

Для локального стенда нужны Docker и Compose v2. Из корня репозитория выполните

```bash
docker compose up --build -d
docker compose ps -a
docker compose logs migrate seed
```

PostgreSQL хранит каталог в именованном томе `catalog`. После проверки
готовности базы dbmate применяет миграции, затем сервис `seed` проверяет
контрольную сумму фида и загружает каталог, справочник, правила допродажи и
синтетические профили покупателей. Повторный запуск с тем же снимком сохраняет
данные. Успешные одноразовые сервисы завершаются с кодом выхода 0.

Откройте поиск по адресу `http://localhost:8080/search`. Введите «астра линукс воронеж» или «сервер». Ссылкой на выдачу можно поделиться, параметр `q` в адресе сохраняет запрос. Раздел `/staff` показывает журнал поисков и опубликованные сравнения. В `/design-system` собраны компоненты Needle.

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

Пароль и локальный порт PostgreSQL можно задать в `.env` через
`POSTGRES_PASSWORD` и `POSTGRES_PORT`. Стандартная поставка запускается без
платных ключей. Для сборки с необязательными SDK используется
`LLM=true docker compose build backend seed`.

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

На запущенном стенде выполните:

```bash
docker compose exec -T backend python -m app.simulate_traffic
```

В разделе сотрудника выберите «Синтетические данные». Таблица показывает оба движка за выбранный период. Повторный запуск с тем же именем когорты сохраняет прежние записи. Для отдельного набора сессий укажите `--cohort` с новым именем.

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

Все необязательны: без них работает офлайн-реализация.

| Переменная | По умолчанию | Что задаёт |
|---|---|---|
| `DECISION_MODEL` | `lexical` | `lexical` — офлайн-замена; `system_one` — HTTP-модель по контракту `/v1/systemone` |
| `DECISION_MODEL_URL` | `https://api.typesafe.ai` | Адрес модели для `system_one`, например локальный `laya-serve` |
| `DECISION_MODEL_API_KEY` | пусто | Ключ для `system_one`; без него заголовок `Authorization` не отправляется |
| `DECISION_MODEL_TIMEOUT_S` | `10` | Таймаут запроса к модели, секунды |
| `LANGUAGE_MODEL` | `none` | `none`, `claude` или `codex` |
| `LANGUAGE_MODEL_CACHE_ONLY` | `false` | При `true` задачи читают сохранённые ответы выбранной модели. При промахе кэша работают доменные правила. Обращений к провайдеру нет |
| `LANGUAGE_MODEL_TIMEOUT_S` | `8` | Время ожидания одной языковой задачи в секундах. При истечении поиск возвращается к правилам |
| `BACKEND_PORT` | `8000` | Порт бэкенда на хосте в Compose |
| `LLM` | `false` | Сборка: `true` ставит в образ SDK Claude и Codex |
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
