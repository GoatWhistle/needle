# Session state

Updated: 2026-11-26, Europe/Moscow

## Explicit user instructions

с помощью telegram mcp почитай ИИкузница. Хакатон, Умный поиск на сайте. Чат задачи ИИКузница ; это буквально два чата, в которых есть все моменты. Я решаю кейс - умный поиск на сайте. просто прочитай все и сделай выводы по прочитанному

ну вот задача брат https://xn--80ancabkw0c4a.xn--p1ai/cabinet/developer/tasks/fef44606-dbb6-4062-8c2d-7ce0826ac25a , зайди с помощью chrome in computer use и ознакомься. потом все прокинь в файлы как ТЗ

изучи ТЗ кейса

давай начинай, вопросы: стенд - плевать, все есть; LLM - так как все должно писаться по чистой архитектуре, то просто сделай провайдер codex agent sdk и подключи его как адаптер , сделай корректные порты. для тестов пока локально разревнутого кодекса возьму; на команду плевать; ты же понял, что все пишется по чистой архе? если да, то пошли все обсуждать дальше

да, согласен, фиксируй ADR и пошли к доменной модели; зачем тебе вообще это? ты же знаешь брат , что все ок

и смотри. ты проектируй лишь! ты не пиши код!

ок, со всем согласен, пошли к сущностям

да, пошли к схеме. так уже лучше. ты будто бы перепромтился

отправили бриф, иди изучи его. (скачай локально, транскрибируй)

используй telegram mcp брат

https://my.mts-link.ru/j/softline/28838807109/record-new/28474015886

может это дело пропишет при реализации сам агент? ну типо это будет просто писать агент, я хотел это все потом обернуть в план

1 и 2 - один агент будет одновременно писать и то и другое , так гораздо лучше. мне важно чтобы ты реально без вранья положил все описание кейса решение и реализацию в проект наш. также еще пришел брифинг. почитай. возможно что-то изменилось:/Users/kaifarikman/hackathons/needle/brief/sources/briefing-transcript.txt , обдумай нормально

так. теперь пропиши план по реализации нашего решения в md , убери все открытые вопросы(из репы) и отправь мне тупо их в чат

переведи на английский и план назови plan-v1.md

ну и еще нужно про субагентов ему сказать, чтобы максимум использовал их два(юудет делать кодекс поэтому пусть astra 6.2 использует или sol 6.2) ,  а также укажи буквально мне промт который я отправлю ему в goal

убери фиксацию времени вообще во всех задачах. мы не работаем по времени

так. спуллься. пришла дизайн система для всего проекта , чтобы ты по ней присал фронтенд

## Current state

- Active task: implement [plan v1](../work/plan-v1.md) in order, beginning with E0. Branch `feat/smart-search` created from `docs/smart-search-design` at `85e0f334fbe99e177dc2fa4a03337c251df4ce35`. SDK defaults and the required package upgrade belong in the first commit.
- No live model calls or pushes. Freeze evaluation inputs before the first run. The user selected the delivered Needle design system for E2. Stop on a data contradiction and agree the correction.
- Sources: [brief](../brief/README.md), [catalog analysis](../work/research/catalog-feed.md), [solution](../work/solution.md), [domain](../work/domain-model.md), [schema](../work/schema.md), [ADRs](../docs/adr/).
- The cabinet shows 28 November at 12:00 MSK, the regulations 10:00. The plan has no time boxes: stages go by order and Done criteria.
- Previous SDK smoke test with the local login verified the defaults on SDK 0.172.0. Any new live run requires a manual request.

## E0 and E1 verified; E2 next

- Branch feat/smart-search, E1 report revision 08a11e9. E0 data import, embeddings, frozen labels and store capture are on the branch. [Evaluation and limitations](../docs/evidence.md).
- E1 verified with Ruff, mypy, backend unit and real Postgres HTTP integration tests. The macOS native normalization crash is resolved. The frozen run covers both engines and the store; each smart result group has four distinct available families or the correct shortfall.
- Merged origin/main at 5604c17 via 566eca2. The user selected [Needle](../docs/design-system.md) for all frontend work. Frontend verify passed. The local showcase is distinct from the production API search. No outstanding failed stage checks.
- E2 next: implement the buyer search and staff metrics on the real API with the delivered tokens and components. Verify demo steps 1–4 in both themes and languages. E3 and E4 follow. Keyless Compose project needle-e0-verify uses port 18081; API 18001.
