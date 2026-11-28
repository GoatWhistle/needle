# Скриншоты Needle

Витрина снята на серверном демостенде. Остальные кадры сняты 28 ноября 2026 года на локальном стенде на правилах. На обоих стендах загружен фид Softline, интерфейс на русском. Страница выбирает снимок под тему оформления. Ссылки под кадрами открывают оригиналы в полном разрешении.

## Витрина

<picture><source media="(prefers-color-scheme: dark)" srcset="storefront.dark.png"><img src="storefront.light.png" width="880" alt="Витрина Needle с поиском, переходами к подбору лицензии и карточками из фида Softline."></picture>

<sub>Стартовая страница покупателя. Под поиском видны примеры запросов, затем идут категории и товары.</sub>

[Светлая тема](storefront.light.png) · [Тёмная тема](storefront.dark.png)

## Сравнение с BM25

<picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="compare-mobile.dark.png"><source media="(max-width: 600px)" srcset="compare-mobile.light.png"><source media="(prefers-color-scheme: dark)" srcset="compare.dark.png"><img src="compare.light.png" width="880" alt="Сравнение одного запроса. BM25 ничего не нашёл, Needle исправил раскладку и нашёл Kaspersky Standard."></picture>

<sub>Верхняя часть страницы после выбора «Раскладка». Оба ответа получены через оценочный API. По ссылке «Открыть полную выдачу» можно продолжить покупку.</sub>

[Компьютер, светлая](compare.light.png) · [Компьютер, тёмная](compare.dark.png) · [Телефон, светлая](compare-mobile.light.png) · [Телефон, тёмная](compare-mobile.dark.png)

## Выбор лицензии

<picture><source media="(prefers-color-scheme: dark)" srcset="licence.dark.png"><img src="licence.light.png" width="880" alt="В боковой панели Astra Linux Special Edition выбрана версия Воронеж. Раскрыты характеристики конкретного предложения."></picture>

<sub>Запрос «астра линукс воронеж». После фильтра по версии сервер вернул 287 позиций из 803. В раскрытой строке видны цена, вид лицензии и срок действия.</sub>

[Светлая тема](licence.light.png) · [Тёмная тема](licence.dark.png)

<details>
<summary>Та же лицензия на телефоне</summary>

<picture><source media="(prefers-color-scheme: dark)" srcset="licence-mobile.dark.png"><img src="licence-mobile.light.png" width="320" alt="Экран телефона. Панель вариантов Astra Linux показывает выбранную версию и характеристики лицензии."></picture>

<sub>Окно 375 × 812. Фильтры, количество вариантов и характеристики доступны в одной панели.</sub>

[Светлая тема](licence-mobile.light.png) · [Тёмная тема](licence-mobile.dark.png)

</details>

## Кабинет магазина

<picture><source media="(prefers-color-scheme: dark)" srcset="staff.dark.png"><img src="staff.light.png" width="880" alt="Обзор синтетического трафика. Слева неудачные запросы со ссылкой для аналитика, справа популярные запросы."></picture>

<sub>Источник «Синтетические данные», движок «Умный поиск». У группы skaner-vs три запроса. Размеченный спрос на отсутствующие товары показан отдельно.</sub>

[Светлая тема](staff.light.png) · [Тёмная тема](staff.dark.png)

## Как переснять

Запустите стенд и убедитесь, что в кабинете есть синтетическая когорта. Для съёмки нужны зависимости `presentation/` и установленный Chrome. Из корня репозитория выполните две команды.

```bash
npm --prefix presentation ci
node presentation/tools/catalogue-shots.mjs
```

По умолчанию сценарий открывает `http://127.0.0.1:8080`. Другой адрес можно задать через `E2E_BASE_URL`, путь к браузеру — через `CHROME_PATH`. Сценарий проходит маршрут покупателя в чистой сессии, проверяет ответы поиска и выбирает синтетические данные в кабинете. Размер окна на компьютере 1440 × 820, на телефоне 375 × 812, масштаб PNG — 2×. Для сравнения поисковиков в кадр входит область от шапки до конца разбора, строка поиска в шапке перед съёмкой очищается.

[Маршрут жюри](../for-jury.md) · [README проекта](../../README.md)
