# Схема Postgres

Рабочая версия от 2026-11-26 по [доменной модели](domain-model.md). PostgreSQL 16, миграции dbmate,
SQL без ORM ([ADR 0002](../docs/adr/0002-postgres-with-in-process-indexes.md)). Перечисления —
`text` с `CHECK`, чтобы добавлять значения без пересоздания типа. Деньги — копейки в `bigint`.

## Каталог

**vendor** — около 1,2 тыс. строк

| Колонка | Тип | Примечание |
|---|---|---|
| id | `int` PK | Последовательность |
| name | `text` | Уникально |
| slug | `text` | Из `vendorUrl`, уникально |

**category** — около 400 строк

| Колонка | Тип | Примечание |
|---|---|---|
| id | `int` PK | id узла из фида |
| name | `text` | |
| parent_id | `int` FK → category, null | Корень — null |

**family** — 4,4 тыс. ПО + до 8,1 тыс. оборудования

| Колонка | Тип | Примечание |
|---|---|---|
| id | `int` PK | Последовательность |
| feed_group_id | `int` null, уникально | `group_id` для ПО; null для оборудования |
| name | `text` | Название узла `group_id`; для оборудования — очищенное название позиции |
| vendor_id | `int` FK → vendor | |
| category_id | `int` FK → category | `categoryId` позиций |
| product_type | `text` CHECK | software, hardware, service |
| purpose | `text` null | Обогащение |
| attributes | `jsonb` null | Обогащение: ОС, редакция, лицензия |
| enriched_by | `text` null | Модель обогащения |
| popularity | `real` | Синтетика |
| margin | `real` | Синтетика |

Индекс: `(category_id)`.

**position** — 136 тыс. строк

| Колонка | Тип | Примечание |
|---|---|---|
| id | `int` PK | id оффера из фида |
| family_id | `int` FK → family | |
| name | `text` | |
| url | `text` | |
| price | `bigint` | Копейки |
| old_price | `bigint` | Копейки |
| available | `boolean` | |
| picture_url | `text` null | |
| attributes | `jsonb` | `param` из фида: имя → список значений |

Индекс: `(family_id) WHERE available AND price > 0` — выбор представителя смотрит только
доступные позиции.

**embedding** — векторы для индекса в памяти; без них старт ждал бы пересчёта минутами

| Колонка | Тип | Примечание |
|---|---|---|
| family_id | `int` FK → family, null | |
| category_id | `int` FK → category, null | |
| model | `text` | |
| vector | `real[]` | |

`CHECK (num_nonnulls(family_id, category_id) = 1)`, уникально `(family_id, category_id, model)`.

## Справочник и связи

**synonym**

| Колонка | Тип | Примечание |
|---|---|---|
| id | `int` PK | |
| text | `text` | Как написали |
| normalized | `text` | Уникально (R5) |
| vendor_id / family_id / category_id | `int` FK, null | `CHECK (num_nonnulls(...) = 1)` — ровно одна цель |
| origin | `text` CHECK | catalog, enrichment, transliteration, agent |
| created_at | `timestamptz` | |

Три внешних ключа вместо пары «вид + id»: база сама не даст синониму указывать на удалённое.

**relation**

| Колонка | Тип | Примечание |
|---|---|---|
| from_family_id | `int` FK → family | |
| to_family_id | `int` FK → family | `CHECK (from_family_id <> to_family_id)` |
| kind | `text` CHECK | compatible, complements, richer_edition, analog |
| source_url | `text` NOT NULL | |
| source_quote | `text` null | Фрагмент страницы вендора |

PK `(from_family_id, to_family_id, kind)`.

**upsell_rule** — десятки строк

| Колонка | Тип | Примечание |
|---|---|---|
| category_id | `int` FK → category | |
| needed_category_id | `int` FK → category | `CHECK (category_id <> needed_category_id)` |
| reason | `text` | Показывается покупателю: «к офисному пакету обычно нужен антивирус» |
| origin | `text` CHECK | briefing, team, model |

PK `(category_id, needed_category_id)`.

## Покупатели и журнал

**customer** — 10–20 синтетических профилей

| Колонка | Тип | Примечание |
|---|---|---|
| id | `int` PK | |
| name | `text` | «ООО Пример (синтетика)» |
| segment | `text` CHECK | smb, corporate, government, individual |
| purchased_family_ids | `int[]` | История покупок |

**search_log** — живой и синтетический трафик

| Колонка | Тип | Примечание |
|---|---|---|
| id | `uuid` PK | |
| session_id | `uuid` | |
| customer_id | `int` FK → customer, null | Анонимный — null |
| engine | `text` CHECK | smart, baseline — один и тот же трафик прогоняется обоими для «до и после» |
| query | `text` | |
| normalized | `text` | |
| intent | `jsonb` | |
| shown_family_ids | `int[]` | В порядке выдачи |
| available_count | `int` | Семейства с доступным представителем |
| trace | `jsonb` | Шаги, кто решил, длительность, модель и токены |
| clicked_family_id | `int` null | Единственные поля, которые меняются после записи |
| ordered | `boolean` | |
| synthetic | `boolean` | |
| created_at | `timestamptz` | |

Индексы: `(engine, synthetic, created_at)` для метрик, `(session_id, created_at)` для
переформулировок. Неудачность (R8) считается запросом, не хранится.

**proposal**

| Колонка | Тип | Примечание |
|---|---|---|
| id | `int` PK | |
| kind | `text` CHECK | synonym, catalog_gap |
| cause | `text` CHECK | not_in_catalog, not_found, unavailable, ambiguous |
| queries | `text[]` | Типичные запросы кластера |
| search_count | `int` | Сколько неудачных поисков в кластере |
| synonym_text | `text` null | Для kind = synonym |
| vendor_id / family_id / category_id | `int` FK, null | Цель синонима |
| gap_description | `text` null | Для kind = catalog_gap |
| evidence | `jsonb` | Запросы до и после, изменение метрик набора |
| status | `text` CHECK | pending, accepted, rejected |
| created_at / decided_at | `timestamptz` | |

`CHECK`: у synonym есть текст и ровно одна цель, у catalog_gap есть описание.

## Служебное

**llm_cache** — кэш онлайн-вызовов модели ([ADR 0001](../docs/adr/0001-llm-task-ports.md))

| Колонка | Тип | Примечание |
|---|---|---|
| task | `text` | intent, judge |
| input_key | `text` | Нормализованный запрос и при необходимости id кандидатов |
| output | `jsonb` | |
| model | `text` | |
| input_tokens / output_tokens | `int` | Для расчёта стоимости |
| created_at | `timestamptz` | |

PK `(task, input_key, model)`.

## Как наполняется

| Шаг | Таблицы |
|---|---|
| Импорт фида | vendor, category, family (ПО), position; synonym с origin = catalog |
| Семейства оборудования | family (hardware), position.family_id |
| Обогащение | family.purpose, attributes, product_type; synonym с origin = enrichment, transliteration |
| Эмбеддинги | embedding |
| Правила допродажи | upsell_rule |
| Связи вендоров (P2) | relation |
| Синтетика | family.popularity, margin; customer; search_log с synthetic = true |

Все шаги идемпотентны: повторный запуск не дублирует строки и пропускает уже обогащённое.
Индексы BM25 и FAISS собираются при старте приложения из family, synonym и embedding.
