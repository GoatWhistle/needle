# Исходные материалы

Сверено 26 ноября 2026 года. В папке кейса три файла. Шаблон экономики опубликован в форме сдачи, положение — на сайте конкурса, FAQ — в канале организаторов.

| Локальная копия | Источник | Объём | SHA-256 локального файла |
|---|---|---|---|
| [Mindbox.yml.gz.xml.gz](Mindbox.yml.gz.xml.gz) | [Оригинал](https://drive.google.com/file/d/1l0PIJWQ6u7nwymZhp-A2tVTTkg7ugg2E/view) | XML в gzip | `8c51712d109c7fa09777bd343eca00a85fccaf01ec6eaff695eb2275d336bef0` |
| [cost-template.xlsx](cost-template.xlsx) | [Оригинал](https://drive.google.com/file/d/1TjQRRsfafywe193cGyENUNq0VkkGCQxN/view) | 1 лист | `99c7f406cf45c4b532865133d346616767725671df4853759b4ef830b7aac15f` |
| [faq.txt](faq.txt) | [Оригинал](https://docs.google.com/document/d/13TNfSRm5cWIjZA-nmWxZbJoJ9AghHc_kWwY_EHR6n0A/edit) | 12 вопросов | `2a115c279fe0331ea62cf00f16765cf4e1a16265fa43ab5eeeed7a4af0a9dc10` |
| [briefing-transcript.txt](briefing-transcript.txt) | [Запись кик-оффа 26 ноября](https://my.mts-link.ru/j/softline/28838807109/record-new/28474015886) · [публикация в чате](https://t.me/c/5814596989/62) | 24:25, автоматическая расшифровка с таймкодами | `d19dfb8f86229367ad70e10c84ce1edbb27080394852241b9dccd9248d4c85b1` |
| [regulations-v1.html](regulations-v1.html) | [Оригинал](https://иикузница.рф/regulations/v1.html) | HTML | `ef0a6ef29a6c979e857137006330cd9d996f89685807bd8f518df52755ee4fa4` |
| [Выборка поисковых запросов.xlsx](%D0%92%D1%8B%D0%B1%D0%BE%D1%80%D0%BA%D0%B0%20%D0%BF%D0%BE%D0%B8%D1%81%D0%BA%D0%BE%D0%B2%D1%8B%D1%85%20%D0%B7%D0%B0%D0%BF%D1%80%D0%BE%D1%81%D0%BE%D0%B2.xlsx) | [Оригинал](https://drive.google.com/file/d/14mr7BVMGiQK-vWVv6NV8-CS5h2lml_ay/view) | 1 лист | `18ccd58c1fc2911a5b635b96591f94bd4cf02cd99dc532d9eb686c89eb80c394` |
| [ИИкузница_—_Умный поиск на сайте.pdf](%D0%98%D0%98%D0%BA%D1%83%D0%B7%D0%BD%D0%B8%D1%86%D0%B0_%E2%80%94_%D0%A3%D0%BC%D0%BD%D1%8B%D0%B9%20%D0%BF%D0%BE%D0%B8%D1%81%D0%BA%20%D0%BD%D0%B0%20%D1%81%D0%B0%D0%B9%D1%82%D0%B5.pdf) | [Оригинал](https://drive.google.com/file/d/1ZMVxRKm0c41A2--ihZNS-cTuLIl3Q0Hv/view) | 5 страниц | `ff9dc2a503d63e22a90517f5179d7ae63b3ad559e09c516ceedca731f2b9ae6e` |

## Что в данных

- **Каталог.** Исходный файл называется `Mindbox.yml.gz.xml`. Внутри обычный XML с датой фида 25.11.2026 14:12. Для репозитория сжат без потерь. Потоковый подсчёт всех элементов дал 136 040 записей `offer` и 9 311 записей `category`. Среди полей предложений встречаются название, вендор, категория, URL, описание, цена, прежняя цена и параметры. Около 200 тысяч наименований в презентации — оценка всей матрицы заказчиком.
- **Выборка.** На листе Sheet1 после заголовка десять строк. У каждой пары есть запрос и URL целевого первого товара или категории. Это примеры ожидаемой выдачи. Отдельного файла с логами кликов и заказов в папке на момент проверки нет.
- **Шаблон экономики.** Исходная книга с листом «Расчёт», без заполнения командой.

Для восстановления исходного фида из корня проекта:

```sh
gzip -dc brief/sources/Mindbox.yml.gz.xml.gz > Mindbox.yml.gz.xml
shasum -a 256 Mindbox.yml.gz.xml
```

SHA-256 исходного XML: `27eaec9e77942c61d58b3c04dcaa8991c707dc0fcb64a6442a7408d9908cb148`.
