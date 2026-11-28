# Search v4 research · unseen intent and product relations

28 November 2026, local Compose stand, branch `feat/smart-search`, checkout `ae2e4fd`. Dates and denominators below refer to this investigation unless a historical run is named. Implementation and release thresholds are in [plan v4](../plan-v4.md).

## Results under the decisions of 28 November

The two query cohorts behave differently on the same stand. **23/30** paraphrases of the customer's ten references put the target first (76.7%). For a buyer describing a task without a vendor it was **3/20** (15%). Do not pool these rates or interpret the mix as traffic. The earlier P01–P46 study below explains mechanisms and remains a separate historical run.

| Rules only, 28 Nov | Customer references, V01–V30 | Vendorless needs, T01–T20 |
|---|---:|---:|
| Relevant first | 23/30 | 3/20 |
| Empty main result | 1/30 | 13/20 |
| Four priced exact/replacement roles | 23/30 | 5/20 |
| HTTP p50 / nearest-rank p95 | 173 / 426 ms | 147 / 314 ms |
| Would enter the proposed repair loop on current outputs | 6/30 (20%) | 13/20 (65%) |
| Projected terminal p95, 6 s incremental repair time | 6.38 s | 6.16 s |

**Decision.** Deliver the rules version immediately, run the detect → rewrite → retrieve → category and licence checks → verdict loop on difficult results, then deliver the verified revision with a model label. Show the same decisions in the staff area. Populate a full-feed graph from vendor, catalog and validated offline-model origins. Keep each reason's origin through import, ranking, trace and display. Only vendor-origin evidence requires a URL. This work addresses search, recommendations and visible agent behaviour within the six equally weighted jury criteria. The owner reviews [plan v4](../plan-v4.md) before another agent implements it.

## Original discovery summary

1. Protect real words before keyboard decoding and fuzzy edits. Seven first-result failures began with a destructive correction. The proposed guard preserved all 64 legacy intents in an offline replay.
2. Resolve a shopping task to a reviewed set of capable families, including named brands and unavailable inventory. On 23 of 31 failed cases with a catalog target, BGE-M3 had already retrieved an appropriate witness.
3. Judge the displayed result before spending a model call. Return the rules result immediately. If evidence is weak, allow one restricted choice of catalog scope and re-run deterministic search once. Three current live calls helped one of two attempted queries.
4. Import reviewed, directed relations and show the reason for each recommendation. Only 16 of 32 hand-checked proposals support the claimed scope.
5. Keep four credible products visible where possible. Count verified purchases separately, identify what the buyer still has to check, and label renewal-only inventory for a named product. One diagnostic returned one verified antivirus family plus four pending families.

## Probe set and baseline results

**Protocol.** Before the first POST, the 46 literal queries, expected first results and scoring rule below were saved here (SHA-256 of that first draft `3b13f8137e32cc480a7be6d25ecde81a6a08e888ee4e0c72cb3cad90eade5f41`). Case-fold, ё→е, tokenize and collapse whitespace. No duplicate among the 46 or overlap against 496 distinct normalized strings from the benchmark JSONs and all partitions of the storefront prototype. Search was sequential, one POST per row to `http://127.0.0.1:8080/api/v1/search`, smart engine, literal false, model false, no profile or reused session. All 46 returned 200, zero model calls and the same trace on a separate GET. The search endpoint journals normal searches by design (`backend/src/app/controller/search/router.py:38–63`). No interaction, approval, admin or seed endpoints were called. The live and SKU diagnostics are outside this denominator.

**Outcome.** A hit means that the first displayed family serves the stated purpose, or a specifically requested unavailable product is explicitly identified. An absent brand needs an absence explanation or a labelled same-task alternative. This is a judgement of first-result relevance. Price, SKU verification and fill have separate measures. **14/46 relevant first (30.4%), 23/46 empty (50.0%), 16/46 with four priced exact/replacement roles (34.8%).** Six of those 16 full groups still led with an unsuitable product. Median/p95 client latency 116/202 ms (nearest-rank p95, one warm-service request per row, includes HTTP and journaling, excludes trace GET). Trace median/p95 113/197 ms. This purposive challenge sample is not an estimate of customer traffic.

Each trace link opens the recorded search on the local stand. “Priced” is `trace.priced_matches`, which counts the product's own roles. The human judgement is independent. N = normalization/correction, I = intent, K = fusion/ranking, A = assembly/display, ✓ = relevant first. Stored links expire if the database is reset.

| ID / trace | Frozen query | Expected first result | Actual first family (ID) | Priced / 4 | First failure or outcome |
|---|---|---|---|---:|---|
| [P01](http://127.0.0.1:8080/api/v1/search/b261720b-6b0a-4e1d-ae50-e3ed88929d34/trace) | антивирус сотрудникам филиала | Endpoint antivirus for workstations | UserGate NGFW (43606) | 4 | K · Category 650 admits a firewall and service SKUs as exact endpoint protection. |
| [P02](http://127.0.0.1:8080/api/v1/search/2a04fa19-c148-4c89-8b32-62dc805a6435/trace) | офисный пакет в отдел снабжения | Office productivity suite | Microsoft Project Standard 2024 (391344) | 2 | I · No suite scope. Project leads a real suite. |
| [P03](http://127.0.0.1:8080/api/v1/search/2a8baec2-55d6-46b8-93fb-f59b48357731/trace) | бухгалтерия микропредприятия | Bookkeeping software or service for a small business | ∅ | 0 | N · Layout decoding replaces both Russian words. |
| [P04](http://127.0.0.1:8080/api/v1/search/70426737-4ca0-427a-a5e2-d191809509ae/trace) | впн между филиалами | VPN software or gateway | ∅ | 0 | I · No VPN scope for the explicit acronym. Neither list contains this named VPN. |
| [P05](http://127.0.0.1:8080/api/v1/search/85696414-4b1b-4833-bbc4-78add9459ac5/trace) | почта для небольшой фирмы | Business email hosting or mail server | ∅ | 0 | N · Mail becomes soil. |
| [P06](http://127.0.0.1:8080/api/v1/search/55462fc5-bb6e-4cb6-bba4-810d8c38a3c5/trace) | корпоративные почтовые ящики | Business email hosting or mail server | ∅ | 0 | K · Both channels supply mail products. No family survives ranking. |
| [P07](http://127.0.0.1:8080/api/v1/search/67bbb793-1615-45a2-84a8-067252bc853d/trace) | делать копии виртуальных машин | VM backup software | Сменная батарея для ИБП Delta DT 12150 (-530621) | 4 | N · First verb becomes Delta, copies become copiers. |
| [P08](http://127.0.0.1:8080/api/v1/search/5423bcdb-277b-4b1f-a676-04b5e0b086f9/trace) | созваниваться с коллегами по видео | Video meeting service or server | ∅ | 0 | K · Meeting server is retrieved but the task gate drops it. |
| [P09](http://127.0.0.1:8080/api/v1/search/c703df2b-1a2b-4b4a-a3cd-ae3ff55104c9/trace) | удаленно видеть рабочий стол клиента | Remote desktop control | Удаленный рабочий стол с GPT (445510) | 1 | N · Seeing becomes Evident. The GPT virtual workstation cannot control a client's PC. |
| [P10](http://127.0.0.1:8080/api/v1/search/150948fc-680c-4364-be33-6b06907bc0f6/trace) | чертить детали в трех измерениях | Mechanical 3D CAD | ∅ | 0 | K · 3D CAD candidate disappears before assembly. |
| [P11](http://127.0.0.1:8080/api/v1/search/c2f5c2c4-be18-4333-a779-473cd7361c51/trace) | чем подписывать документы электронной подписью | Document signing software or CSP | ∅ | 0 | K · Document-signing family in dense hits, empty plan. |
| [P12](http://127.0.0.1:8080/api/v1/search/4fafd6a1-9589-4794-ab4b-26000e7fdae9/trace) | защитить ноутбуки фирмы от вирусов | Endpoint antivirus for workstations | Ноутбук Гравитон Н14И-ТП Intel Core i5-1135G7 (черный) (-539400) | 4 | I · The protected object becomes the product. The output is laptops. |
| [P13](http://127.0.0.1:8080/api/v1/search/7c750470-fca6-4d3a-9a10-8856103d95f0/trace) | управление остатками на складе | Inventory management software | ∅ | 0 | K · Inventory system in dense hits, empty plan. |
| [P14](http://127.0.0.1:8080/api/v1/search/a93bbbef-be83-4887-83e6-5cdb1a2cb5ae/trace) | офисные таблицы и презентации | Office suite including sheets and slides | ∅ | 0 | K · Suite in retrieval, no planned family. |
| [P15](http://127.0.0.1:8080/api/v1/search/716945a1-7fc6-4939-91de-3a8288274a84/trace) | почтовый сервер для организации | Mail server | Почтовый сервер Tegu (354934) | 1 | ✓ |
| [P16](http://127.0.0.1:8080/api/v1/search/0564723b-6821-4ed8-9c4a-41f16671910c/trace) | безопасный туннель в офис | VPN software or gateway | ∅ | 0 | K · Encrypted tunnel family in retrieval, no planned family. |
| [P17](http://127.0.0.1:8080/api/v1/search/aca47ca8-6192-49f5-935b-d16daca91990/trace) | программа для бухучета предпринимателя | Bookkeeping software or service | ∅ | 0 | K · Bookkeeping bot is retrieved, absent from plan even as an unavailable reference. |
| [P18](http://127.0.0.1:8080/api/v1/search/420415c9-0bbb-4d06-a1d9-5030a530c59b/trace) | система для видеосовещаний | Video meeting service or server | ∅ | 0 | K · Meeting server in retrieval, empty plan. |
| [P19](http://127.0.0.1:8080/api/v1/search/b618397d-62b3-4e14-9fdc-7091ee741f30/trace) | английский интерфейс неважен нужен бэкап | General backup software | Uranium Backup (54520) | 4 | ✓ |
| [P20](http://127.0.0.1:8080/api/v1/search/e51a8a7b-e7b0-4b3b-bf3b-4c1f030a2c9a/trace) | хочу российскую замену виндовс | Desktop or server OS from a Russian vendor | ∅ | 0 | I · Replacement and domestic-origin scope unresolved. |
| [P21](http://127.0.0.1:8080/api/v1/search/b4d7131c-e977-4a6a-bbd6-0bdac1034c60/trace) | альтернатива ворду и экселю | Non-Microsoft office productivity suite | ∅ | 0 | I · Two application names do not resolve to the office-suite replacement task. |
| [P22](http://127.0.0.1:8080/api/v1/search/814494f0-0a1e-44d2-bc44-c773a6b8bb51/trace) | импортозамещение autocad для чертежей | Russian CAD platform | ∅ | 0 | I · AutoCAD source mentioned, replacement task unresolved. |
| [P23](http://127.0.0.1:8080/api/v1/search/f08ddcbf-8e04-416e-9cd1-fc9791da5ee1/trace) | что взять вместо anydesk для поддержки | Remote access product other than AnyDesk | AnyDesk (306539) | 1 | N · Replacement word вместо becomes место; requested source leads. |
| [P24](http://127.0.0.1:8080/api/v1/search/6f183523-a0ee-4986-aec8-4ede93350427/trace) | ноутбук в отдел закупок | Business/general-purpose laptop, exclude gaming | Ноутбук ASUS VivoBook 16 X1605VA-MB2106 Intel Core i5-13420H (черный) (-496397) | 4 | ✓ |
| [P25](http://127.0.0.1:8080/api/v1/search/583e18d0-884b-4b81-b60c-2e1218859288/trace) | стоечный сервер в филиал | Rack server hardware | ∅ | 0 | N · Valid branch/location word becomes Latin keyboard noise. |
| [P26](http://127.0.0.1:8080/api/v1/search/2797c0e7-836f-47eb-af4d-b496021cfaee/trace) | ибп в серверную | UPS hardware, exclude accessories | Cloud Database Professional (412864) | 4 | N · UPS acronym is decoded as unrelated Latin letters. |
| [P27](http://127.0.0.1:8080/api/v1/search/5c0de1d3-4357-4d40-8ff8-59faaa5ff8e4/trace) | монитор на стол сотруднику | Desktop monitor, exclude mounts | Монитор AOC AG493UCX2 черный (-425615) | 4 | ✓ |
| [P28](http://127.0.0.1:8080/api/v1/search/819cd2cc-2823-4301-a503-af67c562efd7/trace) | принтер лазерный в канцелярию | Laser printer or laser MFP | Принтер TSC MH341Т (-432667) | 4 | K · Laser printers lead both indices, thermal-transfer printer leads the plan. |
| [P29](http://127.0.0.1:8080/api/v1/search/2100e0e2-bebd-4ae0-a0cf-082db7c0082d/trace) | касперсикй endpoint | Endpoint protection from Kaspersky | Kaspersky Endpoint Security Cloud (4052) | 4 | ✓ |
| [P30](http://127.0.0.1:8080/api/v1/search/a8261529-3d00-4b51-8d10-cc73abe8db97/trace) | dr web для рабочих компьютеров | Dr.Web endpoint protection | Рабочая станция DEPO Race VT1055 (-535374) | 4 | I · Dr.Web identity lost in mixed brand and purpose request. |
| [P31](http://127.0.0.1:8080/api/v1/search/7e8a1afb-f1c7-4910-bf2d-b4508476bdd7/trace) | астра линкуc special edition | Astra Linux Special Edition | Astra Linux Special Edition (121231) | 1 | ✓ |
| [P32](http://127.0.0.1:8080/api/v1/search/247890c0-06a7-471c-9746-dff8acc28df5/trace) | р7 офис юрлицам | R7 office suite for legal entities/business | ∅ | 0 | A · Correct R7 families planned; license pass finds zero eligible offers. |
| [P33](http://127.0.0.1:8080/api/v1/search/2a5ae3ef-8f62-40f6-8e5b-420577e5f447/trace) | крипто про цсп версия 5 | КриптоПро CSP 5.0 | Программа КриптоПро CSP 5.0 (22268) | 4 | ✓ |
| [P34](http://127.0.0.1:8080/api/v1/search/21c0b1d4-f977-462b-be2f-ab10ee707513/trace) | эннидеск для техподдержки | AnyDesk | ∅ | 0 | I · Purpose of providing support becomes a support purchase constraint; named family is missed. |
| [P35](http://127.0.0.1:8080/api/v1/search/ec674656-8186-4ba3-b021-b76d6eba1381/trace) | труконф для переговоров | TrueConf conferencing software | ∅ | 0 | I · Misspelled brand fails to resolve even with TrueConf first in dense retrieval. |
| [P36](http://127.0.0.1:8080/api/v1/search/76c8f3dd-dbb7-4a21-87ae-d47618c8d783/trace) | макспатрол защита конечных точек | MaxPatrol Endpoint Protection Platform | ∅ | 0 | I · Correct brand token resolves to no family with added purpose words. |
| [P37](http://127.0.0.1:8080/api/v1/search/aa8db6b4-3b01-47f3-9d41-aec4c4bedc05/trace) | 1с транспортная логистика | 1C transport logistics/TMS software | 1С: Транспортная логистика, экспедирование и управление автотранспортом Корп (175664) | 3 | ✓ |
| [P38](http://127.0.0.1:8080/api/v1/search/32c800e9-896a-4475-b111-0113156dff3a/trace) | zoom видеовстречи коллегам | Zoom meetings or explicitly identified absence, exclude image zoom | ∅ | 0 | I · Missing meeting brand yields generic empty state; lexical hit zooms graphics. |
| [P39](http://127.0.0.1:8080/api/v1/search/ee0bfaf0-3f27-4b03-8196-eb2fc0753c84/trace) | softphone pro рабочее место | Softphone.Pro | Softphone.Pro (327084) | 1 | ✓ |
| [P40](http://127.0.0.1:8080/api/v1/search/aaac9882-f4c3-4abf-abe8-330bd1c920bc/trace) | wingate vpn туннель | WinGate VPN | ∅ | 0 | A · Correct WinGate family planned, unavailable; final list empty. |
| [P41](http://127.0.0.1:8080/api/v1/search/f4d2a730-a9b3-445e-b320-ee0b5a915aee/trace) | nanocad платформа 26 | Платформа nanoCAD 26 | Платформа nanoCAD 26 (268540) | 4 | ✓ |
| [P42](http://127.0.0.1:8080/api/v1/search/388eea50-63e2-4ebe-a57d-c75b602e34a4/trace) | icewarp сервер писем | IceWarp mail server | ∅ | 0 | A · Correct IceWarp planned, unavailable; final list empty. |
| [P43](http://127.0.0.1:8080/api/v1/search/ab8ffb34-5387-4f71-88e8-56dadbcb9715/trace) | handy backup от новософт | Новософт Handy Backup | Новософт Handy Backup (277036) | 4 | ✓ |
| [P44](http://127.0.0.1:8080/api/v1/search/1dd78c48-88d9-4d20-a822-08f1c5fbcdde/trace) | lenovo thinkbook для менеджера | Lenovo ThinkBook laptop | Ноутбук LENOVO Thinkbook 16 G8 IRL Intel Core 7 240H (серый) (-501535) | 4 | ✓ |
| [P45](http://127.0.0.1:8080/api/v1/search/180ed0db-80b8-4584-96de-a7a56cdba80b/trace) | depo storm rack | Rack server from the DEPO Storm line | Rack-сервер DEPO Storm 3470S2A (-438239) | 4 | ✓ |
| [P46](http://127.0.0.1:8080/api/v1/search/b4bda3b9-5380-4d91-9a88-e1d884013291/trace) | операционная система ред ос для предприятия | РЕД ОС operating system | Операционная система РЕД ОС (165644) | 4 | ✓ |

## Topic 1. Unseen queries

### Q1. Where failure begins

Of 32 misses, the earliest evidenced breakdown was normalization/correction on 7, intent on 11, retrieval alone on 0, fusion/ranking on 11 and assembly/display on 3. The table assigns one stage per query. Assign N when a changed word destroys a useful meaning, I when an explicit brand, category, qualifier or replacement relation fails to resolve or the protected object is read as the item to buy. For open task phrasing a null category alone is inconclusive. Assign K when a relevant candidate reaches retrieval but the plan discards or misorders it; A when the plan already contains the intended item and finalization removes it. An absent witness in both indices establishes a recall miss for that family, not automatically the first failure for the query. P04, for example, never resolved the buyer's explicit VPN acronym. A diagnosis can have more than one contributing cause. The table and Q5 give enough evidence to change a judgement without changing the observations.

A mechanical empty/nonempty split would miss P01 and P28. P28's returned position identifies thermal-transfer label printing and the lexical and dense indices both ranked an actual laser printer above it. P09's first product supplies a hosted AI workstation, a different purchase from controlling a customer's computer. [Softline product description](https://store.softline.ru/advion/-540021/)

### Q2. Which results warrant a second pass?

Each indicator was scored against the same 14 relevant-first and 32 bad-first judgements. This is retrospective discrimination on the discovery set. For the conservative union estimate, the new scope-mismatch predicate was executable for generic endpoint antivirus. Other future scope predicates and the availability of a model choice menu were not assumed to be measurable on the older build. A gate identifies candidates for repair, not repairs. A false alarm spends time on a search already judged good.

| Predicate evaluated on the rules result | Fires / 46 | Good flagged / 14 | Bad flagged / 32 |
|---|---:|---:|---:|
| No displayed family in groups | 23 | 0 | 23 |
| Fewer than four priced matches | 30 | 4 | 26 |
| First displayed category outside the intent category and its descendants | 0 | 0 | 0 |
| Relative RRF margin ≤5% between the first two family hits | 31 | 11 | 20 |
| Dictionary guard would block a changed token (Q4) | 9 | 0 | 9 |
| Rule confidence below 0.85 | 37 | 6 | 31 |
| Generic resolved endpoint-antivirus scope with a non-endpoint lead | 1 | 0 | 1 |
| Empty, blocked correction, or either scope mismatch before exclusions | 29 | 0 | 29 |
| Same rule excluding explicit SKU constraints and all-unavailable planned pools | **25** | **0** | **25** |

Category-ID mismatch was applicable on only nine rows with resolved category and a first result. A firewall is filed in the business antivirus category, hence a perfect category-ID match can still be wrong. The semantic mismatch row uses the existing endpoint classifier for a category-only business-antivirus request (P01). It is a diagnostic lower bound for the proposed broader capability checks. Relative margin = (first − second)/first, excluding category hits, on the replayed fused list. Guard IDs are in Q4. P32, P40 and P42 have an entirely unavailable planned pool. P34 carries an explicit support constraint even though the buyer describes a use. Keep SKU truth in the deterministic pass. Expected shortages like these are poor reasons to call a language model.

**Decision.** Assemble, verify and inspect first. Try deterministic repairs first: retain the literal reading when a guard rejects an edit, expand a validated purpose, and recover a known unavailable family with disclosure. With the switch on, consider one model pass only if the final visible results are empty, contradict known scope, or still lack independently grounded support after a blocked correction. Suppress for literal/BM25 mode, explicit purchase/capacity constraints and a proven stock-only shortfall. The 25/46 figure applies to current outputs before these repairs (and counts all nine blocked edits as unresolved for that upper estimate). Re-measure actual calls after the deterministic fixes. Neither four results nor a high rule confidence establishes quality. A low fusion margin by itself would fire on 11/14 good results.

The initial experiment gave the model the **original buyer text** plus bounded scope IDs. The adopted design also requires a grounded rewritten query and runs the explicit agent steps described below. Retrieve once more using that scope and the preserved constraints. Accept only a grounded improvement over the rules result; keep it on timeout, unknown ID, empty trusted pool or no improvement. Free rewriting could erase a licence constraint. Judging a 12-item shortlist cannot recover a family outside it. The live P14 judge also accepted a table product for a suite request. Ports and acceptance ordering are specified in G3.

### Q3. Category intent

**Measured on 2026-11-28.** Reused `CatalogFeed`, `ImportCatalog`, `MemoryView.documents`, and the pinned enrichment snapshot through `aliases_for`. The in-process view contained 11,446 families, 382 category nodes and 15,044 raw terms. The stand's read-only catalog GET independently returned 11,446. Category sizes below include descendants using `domain/lexicon.py:build`. "Available" requires at least one available, positive-price offer under `domain/catalog.py:available`. Catalog membership and availability do not confirm SKU suitability. All family IDs and example offer URLs are from `backend/data/feed/catalog.xml.gz` (SHA-256 recorded in `eval-set-v1.json`).

| Concept | Feed finding | Recommended scope |
| --- | --- | --- |
| Antivirus | 650 business antivirus 59 total/31 available, 3775 home antivirus 10/8, 629 SaaS antivirus 7/0. Parent 652 mixes 486/187 including other security tools. Rules already set category 650 for `антивирус` in `domain/intent.py:13–18,117–123`. | Use 650 by default to preserve behavior and expose home antivirus when home is explicit. Keep desktop/endpoint first on generic queries and leave mail, data storage and gateway protection for explicit need. Require request/SKU compatibility for quantified queries. |
| Office suite | 872 office software 96/28, 1145 Microsoft office packages 34/8, 222323 Russian office software 23/14, 870 other office software 28/6. 222323 mixes mixed software roles. Reviewed generic suite examples with offers include 391335, 391338, 397581, 326066 and 326067. Both checked MyOffice records (344604, 414853) and three R7 records (222227, 222293, 330399) have zero available offers. | Use a family-level suite capability within office software. Include MyOffice/R7 as labeled unavailable matches when the user requests them or domestic alternatives. A default suite query ranks verified suites with buyable offers first. [МойОфис source offer](https://store.softline.ru/ncloudtech/x3-std-nb-nl-a-420216/) · [Р7 source offer](https://store.softline.ru/novcommtech/r7dt-rtl-15-1y-be-405988/) |
| Accounting | 12792 accounting software 7/0. Parent 11765 accounting/warehouse/HR 40/10 but available examples are analytics, inventory and warehouse tools. [Existing assessment](../../docs/validation-plan.md#формулировки-задач-и-замены-прогоны-5-и-6) also records absence of acceptable exact accounting products for the 1C task. | Resolve to the accounting category and clearly show lack of buyable matches. Narrow known unavailable listings to applicable offerings, e.g. 257258 is explicitly a white-label bot. Separate any supported adjacent products by relevance. [Bot source offer](https://store.softline.ru/ippuro/-314181/) |
| VPN | No VPN category label. The broad 3656 internet/network category contains 90/28 and includes LirVPN 61018 (2 offers) and MagPro OpenVPN GOST 52577 (5 offers). Remote desktop category 327028 contains 10/9 and is a different task. | Use reviewed family capability evidence with VPN client vs gateway roles. A gateway-only SKU should not lead when a client is requested. An eligible client or gateway can fill a matching slot. Keep remote-desktop tools out of the VPN match set. These are two confirmed available VPN families, not an exhaustive coverage estimate. [LirVPN source offer](https://store.softline.ru/lissisoft/-116020/) · [MagPro source offer](https://store.softline.ru/cryptocom/-446452/) |
| Business mail | 1267 mail clients 9/3, 7413 mail utilities 37/8. Both are mixed. Tegu 354934 (54), BatPost 65933 (3) and MDaemon Messaging Server 16940 (45) are named server offerings. MDaemon 394683 (90) shares the MDaemon vendor and line. The Bat! has client licenses. Yandex 360 and VK Workspace sit in office software and need primary capability evidence for relevant SKUs. | Match documented business mailbox, server or collaboration-suite capabilities, preserving hosted versus self-managed and client versus server. Filter add-ons out of exact matches. Keep multiple family IDs from the same product line below diverse comparable products when available. [Tegu example offer, renewal](https://store.softline.ru/mbklab/tegu-ent-ext-431524/) · [BatPost source offer](https://store.softline.ru/ritlabs/-541215/) · [MDaemon source offer](https://store.softline.ru/alt-n-technologies-ltd/-19574/) |

Feed-only exact category names already become synonyms in `usecase/import_catalog.py:catalog_terms`. A separate offline check of inflected category-label token overlap found 3 label candidates for antivirus including broad 652, 6 for office including hardware, 2 for accounting including the broad parent, and zero for both VPN and mail once the generic token `бизнес` is ignored. Labels/paths are cheap and useful evidence for anchored category language, but cannot provide the required precision across these concepts. A model can propose offline hypernyms and candidate family IDs from the feed. Validation must check meaning and evidence in addition to referential integrity. This avoids request-time model latency and spends review effort only on a small versioned lexicon. A pure curated initial lexicon ships the same mechanism without paid generation. The pinned BGE-M3/FAISS index already contains one vector per category as well as one per family (`search_runtime.py:open_search`, `usecase/search.py:_retrieve`); `domain/ranking.py:candidates` consumes only family hits and does not promote a category hit to intent. Dense classification would reuse the existing index as a baseline, need calibrated category confidence and would need new descriptions for a descriptions-based variant because the feed category DTO exposes only ID, name and parent. Even ideal classification over the current hierarchy has no VPN or business-mail node, and a top-category score cannot validate individual capabilities. Defer dense category classification until a frozen evaluation shows gaps after lexical resolution. The category-name comparison used no online inference.

Scope first, then buyability, role/constraint satisfaction and relevance. Within the same otherwise eligible tier use existing popularity/margin signals as small tie-breakers and disclose their synthetic provenance (`domain/catalog.py:synthetic_signals`, `domain/ranking.py:152–159`). Give domestic options precedence for explicit import-substitution intent, and verify origin through evidence. No availability-independent default promotion. Separate verified matches, labeled unverified/adjacent options and unavailable recorded matches; measure counts separately. When fewer than four verified matches exist, show credible nearby options under their actual labels and disclose the verified shortfall.

### Q4. Correction guard

`domain/keyboard.py:interpret_words` first ranks literal/layout variants on catalog support. It then changes tokens using `domain/keyboard.py:_phrase_words,_correct_word` and `domain/lexicon.py:correct` (transliteration lookup, ratio cutoff 88 at length ≥7 or 83 otherwise, then Damerau–Levenshtein ≤1 and additional Cyrillic-to-Latin fallback). Before the counterfactual, `почта для бизнеса` became `почва для бизнеса` (spelling) and `бухгалтерия` became `,e[ufknthbz` (layout, normalized to `e ufknthbz`). In the latter case, normalization splits decoded punctuation and catalog support prefers the disconnected terms. Both original concepts survive the proposed guard, and still need the Q3 resolver.

**Chosen rule.** Cache `MorphAnalyzer.word_is_known` using the existing analyzer and check Cyrillic alphabetic tokens. Reject layout candidates that change a known surface unless the complete normalized candidate is an unambiguous catalog term or exact catalog family name. Then run original phonetic and spelling proposals. Keep a dictionary-known normalized token if proposed text differs. Permit the change only when every protected change is exact cross-script transliteration and the complete multiword proposed phrase is an unambiguous catalog term or precise family name. Unknown tokens keep existing layout, transliteration, and typo paths. Explicit aliases and inflection remain normalization and do not require the guard to approve a fuzzy edit. This keeps `оптимум` as natural Russian in isolation and permits `optimum` in a supported MTS product phrase. Exact composed-name evidence means token order and all normalized tokens match; one common token or a high fuzzy score is insufficient. Normalize and evaluate the final terms before submitting any correction display. Separately distinguish aliases from corrective edits before changing banners, since v1 recognizes some aliases as transliteration.

**Offline counterfactual on 2026-11-28.** Baseline and guarded runs used the same in-memory catalog above, the current `infer` function and the 64 frozen v1 query strings. Counters group by baseline correction type. No v1 query was sent to the stand or used to calibrate edit thresholds. The guards preserve the full `Intent` dataclass in 64/64 cases, including 8/8 layout, 14/14 transliteration, 4/4 spelling, and 38/38 no correction. A token-only dictionary veto changed one intent: variant-42 `мтс линк оптимум 30` lost resolved family 414326 with no exact-phrase transliteration exception. With the full guard, `почта для бизнеса` remained `почта бизнес`, and `бухгалтерия` remained `бухгалтерия`, both with no correction banner. This compares intent in process. A full ranking and frontend regression check remains for implementation. On the separate 46 frozen stand probe strings, after the same explicit constraint stripping as `Search.execute`, nine blocked edits changed normalized tokens in the offline harness (P03, P05, P07, P09, P12, P23, P25, P26 and P35). None had explicit constraints. Literal normalization differed from current at these nine plus P29, a genuine typo preserved by the guard. This is keyboard-stage evidence, so candidate quality must be scored separately from the guard signal.


### Q5. Where the dense hits went

The API logs only channel cardinalities (`usecase/search.py:226–235`). To observe ranks without querying the stand database, we rebuilt a **separate disposable PostgreSQL instance** with the integration fixture, original migrations and immutable feed, enrichment and vector snapshots. No stand container or repository file was modified by the replay. Reproduce with `backend/tests/integration/conftest.py:database_url,search_database_url`, `app.search_runtime.open_search`, CPU BGE-M3, `OMP_NUM_THREADS=1`. For each recorded normalized query call `engine.lexical.search(q,60)`, `engine.encoder.embed_queries([q])`, `engine.vectors.search(v,60)`, `reciprocal_rank`, then `assemble` with the original inferred intent and inspect the unverified plan. Check `engine.execute(raw, ..., log=False, use_model=False)` independently. All 46 replayed normalized strings, triples of candidate counts **and ordered displayed family lists** matched the HTTP observations. Rank evidence below is from this reproduction. The fresh import yielded 15,044 synonyms, 10 upsell rules, 0 relations. Catalog import contributes 13,356 synonyms ([historical feed count](../../docs/evidence.md#что-загрузилось-в-postgresql)); the 1,688 difference follows enrichment in the replica. These row counts are not exposed by the stand API.

One illustrative family per failed query. L/D are positions in mixed lexical/dense top 60, F is rank in the full reciprocal-rank union, P is the planned family's slot before SKU filtering; dash means absent at that stage. The named witness can be unavailable. P38 is a negative control and is excluded from witness recall.

| Probe | Witness family | L | D | F | P |
|---|---|---:|---:|---:|---:|
| P01 | Kaspersky Endpoint Security Cloud (4052) | – | – | – | – |
| P02 | Microsoft Office 2024 для дома и бизнеса (391338) | 33 | 32 | 19 | 2 |
| P03 | Бот-бухгалтер для предпринимателей (257258) | – | – | – | – |
| P04 | Криптоком «МагПро OpenVPN ГОСТ» (52577) | – | – | – | – |
| P05 | Яндекс 360 для бизнеса. Тариф Минимальный (422088) | – | 7 | 14 | – |
| P06 | Яндекс 360 для бизнеса. Тариф Корпоративный (422094) | 17 | 1 | 5 | – |
| P07 | Paragon VM Backup for ESX (239661) | – | – | – | – |
| P08 | Yealink Meeting Server (435450) | – | 54 | 76 | – |
| P09 | AnyDesk (306539) | – | 5 | 15 | – |
| P10 | IMSI/Design DesignCAD 3D Max (127375) | – | 13 | 25 | – |
| P11 | GlobalSign PDF Signing (113885) | – | 1 | 11 | – |
| P12 | Dr.Web Desktop Security Suite (4069) | – | 51 | 98 | – |
| P13 | МойСклад (67907) | – | 4 | 12 | – |
| P14 | OpenOffice.org (13015) | – | 20 | 36 | – |
| P16 | Криптоком «МагПро КриптоТуннель» (52562) | – | 21 | 42 | – |
| P17 | Бот-бухгалтер для предпринимателей (257258) | 1 | 4 | 1 | – |
| P18 | Yealink Meeting Server (435450) | – | 24 | 45 | – |
| P20 | Операционная система РЕД ОС (165644) | – | 21 | 39 | – |
| P21 | Р7-Офис. Для бизнеса (330399) | – | – | – | – |
| P22 | Платформа nanoCAD 26 (268540) | – | – | – | – |
| P23 | АССИСТЕНТ (120894) | – | 2 | 7 | – |
| P25 | Rack-сервер DEPO Storm 3470E2A (-467607) | – | – | – | – |
| P26 | ИБП Штиль Однофазные (онлайн) STR 1000 ВА / 900 Вт (STR1101L) (-509938) | – | – | – | – |
| P28 | Принтер лазерный Kyocera Ecosys P5026cdn (1102RC3NL0) A4 Duplex Net белый (-514957) | 2 | 1 | 1 | – |
| P30 | Dr.Web Desktop Security Suite (4069) | 5 | 1 | 2 | – |
| P32 | «Р7-Офис» для юридических лиц (222227) | 2 | 1 | 1 | 2 |
| P34 | AnyDesk (306539) | – | 1 | 1 | – |
| P35 | TrueConf Server (50590) | – | 1 | 2 | – |
| P36 | MaxPatrol Endpoint Protection Platform (437421) | 1 | 1 | 1 | – |
| P38 | Dart PowerWEB Zoom for ASP.NET (44659) · false friend | 1 | – | 1 | – |
| P40 | WinGate VPN 8 (65631) | 1 | 1 | 1 | 1 |
| P42 | IceWarp Почтовый сервер (99090) | 1 | 1 | 1 | 1 |

BGE-M3 returned the witness for 23/31 misses with an in-catalog target, the union returned 23/31, and only 4/31 witnesses reached the displayed-size pre-SKU family plan. P02's relevant Office suite was second there. P32, P40 and P42 were removed later. For P05, even *after* “почта” became “почва”, Yandex 360 ranked dense 7, fused 14; the plan discarded it. P06 already had a mail product at dense rank 1. Conversely, the specified VPN witness in P04 never entered either index. The Office alternative in P21 also illustrates sensitivity to the selected witness: R7 was absent but Yandex 360 was retrieved. The number 23 is a witness statistic, not exhaustive recall over every eligible family. Yandex confirms that its business plans include corporate mail. [Vendor capability](https://360.yandex.ru/business/corporate-mail/)

Fusion retains the whole union (`domain/retrieval.py:8–24`); it can lower rank, especially for one-channel hits, but does not truncate hits itself. Candidate eligibility can eliminate them: `domain/ranking.py:33–51,115–153` uses all-word coverage or similarity thresholds, rejects out-of-scope families and treats category membership as sufficient in a resolved category. The rules path then sorts by verdict and score and selects suppliers (`domain/assembly.py:13–29,45–48`). The model path shortlists the first 12 **families** (`usecase/online_search.py:22–25`). Choose scope expansion and post-ranking disclosure first. Raising top-k or changing RRF could improve isolated misses but cannot fix P28's rank-one laser printer or P42's missing price.

### Q6. Model work and latency

The current gate exits at confidence ≥0.85 before seeing displayed quality (`usecase/online_search.py:110–137`). Family/term, vendor/category and unresolved defaults are 0.98/0.85/0.35; purpose, task and ambiguity have additional branches (`domain/intent.py:61–106,169–179`). Explicit licence constraints suppress model work earlier (`usecase/search.py:102–111`). Of 46 rows, 37 had low confidence and 36 were eligible under the other current entry conditions. This is eligibility, not 36 observed calls.

**Live-call ledger.** Three prewritten probes were repeated through the product with `use_model:true`. Every actual task below was uncached and returned an accepted decision; the trace identifies `gpt-6.1-terra` (the configured fast tier). Tokens are input/output; cost was null. One additional, separately identified shadow call exercised the proposed scope-choice contract through the existing local Codex adapter. No evaluation query was submitted to a live model.

| Query and trace | Actual invocation | Task / SDK ms | Tokens | Visible outcome |
|---|---|---:|---:|---|
| [P01](http://127.0.0.1:8080/api/v1/search/942299c7-2bba-414c-9630-693adb30dbe3/trace) | Skipped, 0 calls | — | 0 | UserGate NGFW again. HTTP 376 ms. |
| [P05](http://127.0.0.1:8080/api/v1/search/c75ae255-fc50-48e7-b358-5a692c670f25/trace) | Intent refinement | 7,110 / 5,977 | 9,524 / 73 | Empty → Yandex 360 Business first. Lower choices included consumer Microsoft plans. HTTP 7,228 ms. |
| [P14](http://127.0.0.1:8080/api/v1/search/fe28c7bb-637f-488c-8cdc-80aa498acedd/trace) | Intent refinement | 4,507 / 4,440 | 8,940 / 34 | Proceeded to judgement. |
| P14, same trace | Candidate judgement | 6,174 / 6,111 | 8,141 / 93 | Empty → Prostoysoft Tables. A spreadsheet alone misses the suite requirement. HTTP 10,816 ms total. |
| P01, separate shadow request, no product trace | One structured scope choice via `adapter/llm/codex_agent.py:CodexAgentModel.complete`, fast, low effort | 8,340 wall / 3,882 SDK | 10,813 / 15 | Selected `endpoint` from endpoint, gateway, mail, suites, backup, VPN, accounting and abstain. No products re-ranked. |

Shadow input was the original P01 string plus the eight choices. Instructions required one ID or abstention; choices denoted desktop malware protection, firewall/gateway protection, organizational mail, three office editors, backup/recovery, virtual private network, bookkeeping or unclear intent. The current public API skipped P01. The shadow result supports feasibility of the restricted choice; one favourable choice cannot estimate a new gate's precision or product uplift. At an eight-second end-to-end deadline this particular cold shadow call would have timed out.

**Budget comparison.** Guard, category lexicon, one-hop graph and SKU labelling each require 0 online model calls; measure their local CPU/DB overhead after implementation. As a sensitivity calculation, add exactly 6,000 ms once to each flagged row's *measured* HTTP duration, leave other rows unchanged and take observation 44 of 46. Current rules only: p95 202 ms. Empty-only gate: 23 calls, p95 6,117 ms. Four-short: 30 calls, 6,125 ms. Small margin: 31 calls, 6,182 ms. Scope/quality gate with exclusions: **up to 25 calls, 6,130 ms** on the unrepaired sample. The model-time constant is a scenario, not a fitted or observed p95. The small live probe and the historical 18-SKU Sol run (11.11 s whole-search p95, no ordering gain, `docs/evidence.md:1003–1009`) argue against synchronous replacement as the default UI.

Ship first results immediately, refine at most once if enabled, and return a separately timed final result. Keep the original if the user interacts or navigates, or the model abstains, fails validation or times out. The initial design proposed an 8 s total refinement deadline including provider startup, re-retrieval and verification. Compare first-paint and final p95 independently. The two-stratum follow-up below revises the deadline to 15 s and retains one model rewrite with deterministic checks. G0 freezes the admission, quality and latency thresholds; G6 evaluates them.

## Topic 2. Product recommendations

### Q7. What a relation changes

Use a directed, reviewed `analog` for the same stated job in alternatives or import substitution. Import substitution additionally needs the requested origin, supported task and evidence for domestic origin. For example, desktop text, spreadsheet and presentation work is a defensible scope for Office → Р7, while Outlook/Exchange, macros and format fidelity require separate evidence. A missing source family can resolve to an offline category/task alias, never a fabricated graph endpoint. A `complements` edge places an accessory or companion in «Дополнит решение». A `compatible` edge qualifies an otherwise relevant pair within its evidenced OS/version/platform scope. Compatibility alone establishes neither usefulness nor substitutability. `richer_edition` gets a separately labelled same-line upgrade with the additional capability stated. Keep promotions separate. Current entry points are `domain/assembly.py:33`, `domain/substitution.py:29,37,47,67`, `domain/replacement_scope.py:7`, `usecase/merchandising.py:104,160,219`. A reviewed edge can supersede a hand-coded positive family-pair decision. Keep task, add-on, availability, purchase-mode and SKU filters and the category-rule fallback. Apply fallback to explicitly vetted source/target tasks rather than blindly accepting every family from those categories.

### Q8. Candidate sources, coverage and the edge audit

On 28 Nov 2026, GET /api/v1/catalog returned 11,446 families. Replaying `backend/data/feed/catalog.xml.gz` through `adapter/feed/yml.py:41–116` yielded 11,446 families and 8,431 with at least one available, positive-price position (`domain/catalog.py:42`). Feed snapshot 25 Nov. All counts below use distinct directed family pairs, currently priced endpoints, no self edges, and source coverage over those 8,431. An endpoint's price may belong to a renewal or support SKU. Repeated SKU pairs never inflate coverage.

| Kind | Candidate generation over the feed | Candidate edges | Distinct sources / 8,431 |
|---|---|---:|---:|
| analog | All priced software pairs sharing exact category ID | 151,598 | 1,776 (21.07%) |
| complements | Cross-product of the ten seeded category mappings | 4,002 | 213 (2.53%) |
| compatible | Within the above complement pairs, any priced position pair meeting today's nonempty OS/platform coverage including source version dimensions | 2 | 2 (0.024%) |
| richer_edition | Same vendor, category and lowercased software family name after replacing a whole-word tier with a placeholder. Direction Standard/стандартный/стандартная → Professional/Advanced/Enterprise/расширенный/расширенная | 10 | 10 (0.119%) |

These are proposal-generator yields, neither estimated precision nor maximum achievable graph coverage. The two platform matches (121231/165644 → 406074) can be witnessed by technical-support source SKUs sharing only x86-64 with RuBackup. An architecture string is insufficient to advertise compatibility. The strict-match count also misses vendor-documented pairs outside the ten category rules. Of five families whose names matched МойОфис or Р7-Офис, all five lacked priced available offers (IDs 222227, 222293, 330399, 344604, 414853). They can be sourced, unpriced catalog alternatives. The counts concern the supplied snapshot.

For a Windows replacement, feed families 165644 (РЕД ОС) and 121231 (Astra Linux Special Edition) are candidates by OS role. РЕД СОФТ identifies its workstation/server OS and registry entry 3751. Astra publishes edition- and architecture-specific registry entries. Bind evidence to the particular SKU before claiming domestic origin or deployment fit. [РЕД ОС product specification](https://redos.red-soft.ru/product/red-os/) · [Astra registry references](https://astralinux.ru/accredited-company/)

For vendor-tier evidence use curated, scope-specific vendor documents for stronger relations; registry entries establish origin when verified against the exact product. Feed IDs and offer URLs prove endpoint identity and named purpose, with logical complements explicitly marked as editorial inferences. Vendor/category sameness or a language model alone proves no edge. An offline model can nominate pairs with exact IDs and feed-grounded reasons for validation; reject invented URLs, generic homepages, unsupported capabilities and edition/version mismatches. Run deterministically from approved edges when offline. The migration defines both tables and constraints (`backend/migrations/postgres/20261126112416_catalog_search.sql:66–83`). The seed file contains four briefing and six team mappings; the loader copies them and the view reads them (`backend/data/upsell_rules.json`, `repository/postgres/seed.py:72`, `repository/postgres/view.py:142`). No production relation reader or writer appeared in the source scan. The isolated fresh import in Q5 confirmed zero relations and ten upsell rules. The stand API does not expose either table.

Hand audit, 28 Nov. Eight purposively chosen proposals per kind (32 total), drawn from plausible neighbours, stronger vendor evidence, direction reversals and known false friends. “Accept” means the stated family-level scope is defensible; it does not verify license, origin or stock. “Hold” means insufficient proof. Linked product labels point at concrete offers recorded in the feed; they identify endpoints, while the rationale and linked documents establish or limit the relation. For names in the feed the identity authority is its group ID. This is a challenge sample, not a random precision estimate.

| Kind | From → to (feed family IDs) | Judgment and reason |
|---|---|---|
| analog | [Dr.Web Mail Security Suite (4115)](https://store.softline.ru/drweb/lbp-ac-12m-17-a3-228712/) → [Kaspersky Security для почтовых серверов (3707)](https://store.softline.ru/kaspersky/kl4313rakde-3798/) | Accept. Both protect mail servers. Restrict to that job. |
| analog | [Dr.Web Gateway Security Suite (4143)](https://store.softline.ru/drweb/lbg-ac-12m-20-a3-228760/) → [Kaspersky Security для интернет-шлюзов (3723)](https://store.softline.ru/kaspersky/kl4413rakde-3878/) | Accept. Both secure Internet gateways. |
| analog | [Dr.Web Desktop Security Suite (4069)](https://store.softline.ru/drweb/lbw-bk-12m-10-a3-5317/) → [Dr.Web Mail Security Suite (4115)](https://store.softline.ru/drweb/lbp-ac-12m-17-a3-228712/) | Reject. Desktop versus mail server. |
| analog | [Dr.Web Desktop Security Suite (4069)](https://store.softline.ru/drweb/lbw-bk-12m-10-a3-5317/) → [Расширенная техническая поддержка (4022)](https://store.softline.ru/kaspersky/kl7123rlzdz-5188/) | Reject. Support contract versus endpoint protection. |
| analog | [Кибер Бэкап Стандартная редакция (173614)](https://store.softline.ru/cyberprotect/ps16nl-418697/) → [Wondershare MobileTrans (301727)](https://store.softline.ru/wondershare/mt006-526090/) | Reject. Mobile phone migration is a different job from operational backups. |
| analog | [Microsoft Office 2024 для дома и бизнеса (391338)](https://store.softline.ru/microsoft/ep2-06605-473582/) → [МойОфис Стандартный 3 (344604)](https://store.softline.ru/ncloudtech/x3-std-nb-lnl-a-420216/) | Accept for desktop documents, spreadsheets and presentations. Unpriced target. [MyOffice](https://myoffice.ru/state/editors/). |
| analog | [Microsoft Office 2024 для дома и бизнеса (391338)](https://store.softline.ru/microsoft/ep2-06605-473582/) → [Р7-Офис. Для бизнеса (330399)](https://store.softline.ru/novcommtech/r7dt-rtl-15-1y-be-405988/) | Accept for the three editors only. Unpriced target. [Р7](https://new.r7-office.ru/business/licence/program/). |
| analog | [Microsoft Project Standard 2024 (391344)](https://store.softline.ru/microsoft/ep2-07057-473584/) → [Microsoft Visio Standard 2024 (391350)](https://store.softline.ru/microsoft/ep2-07167-473586/) | Reject. Scheduling a project and drawing a diagram differ despite shared category/vendor. |
| complements | [Microsoft Office 2024 для дома и бизнеса (391338)](https://store.softline.ru/microsoft/ep2-06605-473582/) → [Dr.Web Desktop Security Suite (4069)](https://store.softline.ru/drweb/lbw-bk-12m-10-a3-5317/) | Accept. Endpoint protection for an office workstation. Editorial use-case inference. |
| complements | [AnyDesk (306539)](https://store.softline.ru/anydesk/-402265/) → [Dr.Web Desktop Security Suite (4069)](https://store.softline.ru/drweb/lbw-bk-12m-10-a3-5317/) | Accept. Protect a workstation used for remote access. No integration claim. |
| complements | [МТС Линк Optimum 30 (414326)](https://store.softline.ru/webinar/-535950/) → [Dr.Web Desktop Security Suite (4069)](https://store.softline.ru/drweb/lbw-bk-12m-10-a3-5317/) | Accept. Endpoint security for equipment used for conferencing. Editorial. |
| complements | [Dr.Web Desktop Security Suite (4069)](https://store.softline.ru/drweb/lbw-bk-12m-10-a3-5317/) → [Кибер Бэкап Стандартная редакция (173614)](https://store.softline.ru/cyberprotect/ps16nl-418697/) | Accept. Recover workstation data after infection. Editorial. |
| complements | [Microsoft Office 2024 для дома и учёбы (391335)](https://store.softline.ru/microsoft/ep2-06797-473568/) → [Расширенная техническая поддержка (4022)](https://store.softline.ru/kaspersky/kl7123rlzdz-5188/) | Reject. Office users do not thereby qualify for Kaspersky technical support. |
| complements | [МТС Линк Optimum 30 (414326)](https://store.softline.ru/webinar/-535950/) → [Dr.Web Mail Security Suite (4115)](https://store.softline.ru/drweb/lbp-ac-12m-17-a3-228712/) | Reject. Meeting attendance does not establish a mail server. |
| complements | [Ozeki NG SMS Gateway (40067)](https://store.softline.ru/ozeki-informatics-ltd/-42106/) → [Dr.Web Desktop Security Suite (4069)](https://store.softline.ru/drweb/lbw-bk-12m-10-a3-5317/) | Hold. SMS gateway is in a communications category, but the meeting-participant justification does not apply. |
| complements | [Комплекты документации Рутокен (330309)](https://store.softline.ru/aktiv/-311264/) → [Paragon VM Backup for ESX (239661)](https://store.softline.ru/paragon/psg-5615-bsu-esxcpu6-ua1y-469686/) | Reject. Token documentation is not an ESX workload needing VM backups. |
| richer_edition | [Microsoft Office 2024 для дома и учёбы (391335)](https://store.softline.ru/microsoft/ep2-06797-473568/) → [Microsoft Office 2024 для дома и бизнеса (391338)](https://store.softline.ru/microsoft/ep2-06605-473582/) | Accept. Adds Outlook and documented business usage. [Microsoft FAQ](https://support.microsoft.com/en-us/office/lifecycle/office-2024-and-office-ltsc-2024-faq). |
| richer_edition | [Microsoft Windows 11 Home (Домашняя) (310176)](https://store.softline.ru/microsoft/kw9-00664-380389/) → [Microsoft Windows 11 Pro (Профессиональная) (286676)](https://store.softline.ru/microsoft/fqc-10572-380385/) | Accept. Pro adds domain join and business security. [Windows upgrade](https://support.microsoft.com/en-gb/windows/deployment/install-upgrade/upgrade-windows-home-to-windows-pro). |
| richer_edition | [Кибер Бэкап Стандартная редакция (173614)](https://store.softline.ru/cyberprotect/ps16nl-418697/) → [Кибер Бэкап Расширенная редакция (173615)](https://store.softline.ru/cyberprotect/pa16nl-418698/) | Accept for virtual-host licensing. Extended supports additional hypervisors. [Cyberprotect comparison](https://kb.cyberprotect.ru/articles/vm-standard). |
| richer_edition | [Microsoft Project Standard 2024 (391344)](https://store.softline.ru/microsoft/ep2-07057-473584/) → [Microsoft Project Professional 2024 (391341)](https://store.softline.ru/microsoft/ep2-07001-473583/) | Accept. Professional adds timesheets/resource management. [Project comparison](https://www.microsoft.com/en-us/microsoft-365/project/microsoft-project-enterprise-plans-and-pricing). |
| richer_edition | [Microsoft Project Professional 2024 (391341)](https://store.softline.ru/microsoft/ep2-07001-473583/) → [Microsoft Project Standard 2024 (391344)](https://store.softline.ru/microsoft/ep2-07057-473584/) | Reject. Direction reverses the documented Project tier hierarchy. |
| richer_edition | [Кибер Бэкап Расширенная редакция (173615)](https://store.softline.ru/cyberprotect/pa16nl-418698/) → [Кибер Бэкап Облачный (442025)](https://store.softline.ru/cyberprotect/speam1-536456/) | Hold. Cloud delivery alone proves no superset of features. [Deployment comparison](https://cyberprotect.ru/resources/). |
| richer_edition | [Dr.Web Desktop Security Suite (4069)](https://store.softline.ru/drweb/lbw-bk-12m-10-a3-5317/) → [Dr.Web Server Security Suite (4092)](https://store.softline.ru/drweb/lbs-ac-12m-21-a3-356798/) | Reject. Server and desktop protect different asset classes. |
| richer_edition | [Microsoft Office 2024 для дома и учёбы (391335)](https://store.softline.ru/microsoft/ep2-06797-473568/) → [Microsoft Project Standard 2024 (391344)](https://store.softline.ru/microsoft/ep2-07057-473584/) | Reject. Project Standard is a different product line from Office. |
| compatible | [Microsoft Office 2024 для дома и учёбы (391335)](https://store.softline.ru/microsoft/ep2-06797-473568/) → [Microsoft Windows 11 Home (Домашняя) (310176)](https://store.softline.ru/microsoft/kw9-00664-380389/) | Accept at OS-family level for the PC edition, subject to device/SKU requirements. [Microsoft matrix](https://support.microsoft.com/en-us/office/system-requirements/office-suites-for-individuals-and-families). |
| compatible | [Microsoft Office 2024 для дома и бизнеса (391338)](https://store.softline.ru/microsoft/ep2-06605-473582/) → [Microsoft Windows 11 Pro (Профессиональная) (286676)](https://store.softline.ru/microsoft/fqc-10572-380385/) | Accept at OS-family level for the PC edition. Same Microsoft matrix. |
| compatible | [Microsoft Project Standard 2024 (391344)](https://store.softline.ru/microsoft/ep2-07057-473584/) → [Microsoft Office 2024 для дома и бизнеса (391338)](https://store.softline.ru/microsoft/ep2-06605-473582/) | Accept within Office/Project 2024 deployment scope. [Microsoft Project FAQ](https://www.microsoft.com/en-us/microsoft-365/project/microsoft-project-enterprise-plans-and-pricing). |
| compatible | [Microsoft Project Professional 2024 (391341)](https://store.softline.ru/microsoft/ep2-07001-473583/) → [Microsoft Office 2024 для дома и бизнеса (391338)](https://store.softline.ru/microsoft/ep2-06605-473582/) | Accept within Office/Project 2024 deployment scope. Same Project FAQ. |
| compatible | [Astra Linux Special Edition (121231)](https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/) → [RuBackup OneClick (406074)](https://store.softline.ru/astralinux/rboc0000000dig000sr01-po36-491290/) | Hold. Feed overlap x86-64 cannot prove supported Astra version/edition. |
| compatible | [Операционная система РЕД ОС (165644)](https://store.softline.ru/redsoft/redvirt-sup-vm-std-std-bdl-0224-447373/) → [RuBackup OneClick (406074)](https://store.softline.ru/astralinux/rboc0000000dig000sr01-po36-491290/) | Hold. Same architecture, representative source SKU is support for servers and target offer is for a PC. |
| compatible | [Microsoft Office 2024 для дома и бизнеса (391338)](https://store.softline.ru/microsoft/ep2-06605-473582/) → [Astra Linux Special Edition (121231)](https://store.softline.ru/astralinux/tc1000x8600digsktws00-pr12-482091/) | Reject for native PC installation. Office 2024 PC matrix names Windows. |
| compatible | [Microsoft Office 2024 для дома и учёбы (391335)](https://store.softline.ru/microsoft/ep2-06797-473568/) → [Операционная система РЕД ОС (165644)](https://store.softline.ru/redsoft/redvirt-sup-vm-std-std-bdl-0224-447373/) | Reject for native installation. РЕД ОС is outside that matrix. |

Of 32 proposed edges, 16 accepted, 12 rejected (37.5% clear errors), 4 held (12.5% insufficient evidence). Auto-publishing the sample would release 16/32 unsupported or wrong edges. By kind, accepted/rejected/held counts were analog 4/4/0, complements 4/3/1, richer edition 4/3/1, compatible 4/2/2. Do not rescale purposive rates to 151,598 proposals.

### Q9. Four visible products and honest verification

Keep each buyer constraint attached to its SKU. For each intent group, return the exact/verified primary first, then nearest same-task families with unknown checks, labelled with the specific missing field, then reviewed one-hop analogs in the remaining visible slots. A verified analog may precede an unknown when the user explicitly requests alternatives. Retain separately counted verified, visible, unknown and analog totals. Each buyer sees four **distinct** viable families when four exist; never count duplicate editions of the same family or a known mismatch. A complement may enter a main slot only when both usefulness and compatibility for the selected SKU pair are evidenced; an unverified complement belongs only in the recommendation block. If four credible families cannot be found, show the count and leave the shortfall visible. Unpriced catalog references are labelled and counted separately. Distinguish the numerical four-card requirement from four purchasable matching products. The independent eleven-device probe below also returned one verified plus four unknown. The current code limits pending to four (`usecase/license_selection.py:48–99`). Pin the first three eligible unknowns into the visible group without repeating them in its details.

For MaxPatrol use the customer’s actual purchase intent. Explicit new → exclude a known renewal mismatch from eligible purchases; explicit renewal → rank a verified renewal normally. For a bare named family with only renewal inventory, show the requested family in situ with “Renewal only · existing licence required” and offer credible alternatives; never count the family as a verified new purchase. Today `domain/license_constraints.py:78` supplies an implicit new constraint and `usecase/license_selection.py:117–133` discards mismatches. This UI choice retains the known family without relaxing explicit requirements. The recorded regression was 72→66/82 family-first, of which five losses involved MaxPatrol; it does not establish a five-case recovery until a fresh run (`docs/evidence.md:993`).


Three extra rules-only probes were recorded in the memo before sending those requests, after the 46-row baseline. They check the SKU policy and are excluded from gate statistics:

| Query | Frozen expectation | Measured result |
|---|---|---|
| антивирус для офиса на 11 компьютеров | Count only an available licence meeting eleven devices. | Dr.Web 4069, SKU 228689, verified base licence and “на 11 ПК”; one main card plus four unverified, three complements and one promotion. [Trace](http://127.0.0.1:8080/api/v1/search/89b0d417-9b09-4e51-a8b9-ee01b8fb1b77/trace) |
| MaxPatrol EPP предложение | Identify the requested family and disclose renewal-only inventory. | PRO32 leads. MaxPatrol 437421 is absent from the main group. [Trace](http://127.0.0.1:8080/api/v1/search/2208529b-cb13-4115-b9aa-b590a91ef8ec/trace) |
| продление MaxPatrol EPP для компании | Put an available MaxPatrol renewal first. | Family 437421, SKU 531245, first; feed verifies renewal. Its family verdict is replacement. [Trace](http://127.0.0.1:8080/api/v1/search/0ec0b2d8-c4d6-4089-8f79-0ecc449fbd6f/trace) |

### Q10. Lookup, contracts and acceptance

Use a batched one-hop query over approved outgoing edges for the distinct lead families and required kinds. Order by scoped evidence, task fit, eligible stock, then stable family ID. Deduplicate across blocks; never infer reverse or transitive compatibility, substitute-of-complement or implied import origin. This meets all four block needs. A second traversal requires new evidence that buyers need that specific composition; current sparse coverage makes multi-hop riskier.

Proposed contracts: domain `FamilyRelation(from_family_id, to_family_id, kind, task_scope, evidence, review_state)`, with optional version/edition constraints, exact source quote and date; per-position `ConstraintCheck` and `CompatibilityProof` stay authoritative for selected SKUs. Expose `approved_outgoing(family_ids, kinds)` on `usecase/interface/catalog_view.py`; batch in `repository/postgres/view.py`. Keep candidate/rejected data outside the serving table or explicitly filter reviewed status. Schema already keys by directed triplet; store versioned proof records with scope if multiple different claims attach to the triplet. `usecase/search.py:63` orchestrates; `usecase/license_selection.py:24` evaluates candidate SKUs; `usecase/merchandising.py:104` assigns visible roles and `:219` attaches recommendations. Expose checked/visible counts and reason/evidence fields at the API, not a single overloaded shortfall. No graph database or recursive SQL needed.

Freeze release tests before implementation: independently review every proposed edge of compatibility or domestic origin in the first release, accept zero invalid/unsupported strong claims; stratify at least 30 new, blind-reviewed candidate edges across kinds and report accepted/held/rejected with denominators independently from this challenge sample. Require zero known explicit mismatches counted, zero repeated families across visible blocks, all visible unknowns labelled, 100% four-visible where an independently adjudicated pool contains four eligible choices, and distinguish verified-four and purchasable-four rates. Re-run existing SKU/legacy benchmarks and predeclare reference SKU first ≥9/12, false exact 0/6, legacy family-first ≥66/82 with individual MaxPatrol outcomes; compare verified-first, labelled requested visibility and four-card fill separately.

## Risks and open questions

- The 46 labels were fixed before execution, but the queries were deliberately difficult and the recommendations were informed by their failures. Use them as a regression set and gate calibration aid. Keep the additional blind set in G0 untouched until the final comparison. The current 25/46 gate estimate will change when deterministic coverage improves.
- “In the catalog”, “a currently purchasable match”, and “a visible option worth checking” answer different questions. Five unpriced domestic office families and the three finalization misses illustrate the difference. A generic empty notice for an absent brand (P38) is a failure of explanation even when zero priced results is correct.
- Counts for taxonomy and graph edges are human judgements with declared scopes. P17's bot is a partial family witness; its offer is white-label and unavailable. A future accounting match requires buyer-appropriate evidence. The 32 edge judgements are purposive; the population error rate and the sales impact of showing complements remain unmeasured.
- The model shadow call used a small prepared choice menu. Costs in all model usage records were null. Record the actual provider, cache hit, wall time, token counts and deadline outcomes in the paired run; another subscription, cache or model can give different costs and timing. A lost QA trace after a stand reset is recoverable by replaying the queries; its old UUID is not.
- A family-level statement may cease to apply after a feed refresh, and a registry listing alone cannot certify interoperability. Keep versioned scopes, source quotes and an independent sign-off. With no stronger evidence, keep the relation unserved or confined to the logical companion block. The organizer accepts logical companion reasoning without a sales funnel ([briefing](../../brief/sources/briefing-transcript.txt), 10:43–12:28).


## Separate customer and vendorless probes

Pre-registration: 30 new brand-anchored phrases (three per organizer-01…10 in the order of `backend/benchmarks/eval-set-v1.json`) and 20 new vendorless needs were written with the expectations below, **before** search. TSV SHA-256 `0be175f1f13977ea7e4fc91001bc1ba806da8437f27a016cccc024000d1e6955` (UTF-8, query TAB expectation LF). No normalized duplicate among 50 or overlap with 542 prior strings across current benchmark files and all prototype partitions. A separate equality check against the independent 40 blind labels also found zero overlap. Same POST/trace method as P01–P46, sequential interleaving V01,T01,…,V20,T20 then V21–V30. Exact target or documented acceptable family first counts, including a clearly identified requested-only family; T05 also allowed explicit relevant unavailability. No click outcome assumed. On an isolated replay of the pinned feed, 50/50 matched normalized text, all three retrieval counts and ordered displayed IDs. Individual 1-based lexical/dense/union ranks below are for the listed illustrative witness. Targets and grading were fixed first; stages and witnesses were diagnosed after the run.

| Case / API trace | Query | Frozen expectation | Actual first (family ID) | First failure | Witness ID · L/D/F | Would call |
|---|---|---|---|---|---|---|
| [V01](http://127.0.0.1:8080/api/v1/search/cff61259-0e64-4e2e-8c9e-0d17d83d4031/trace) | астра линукс специальная редакция для филиала | Astra Linux Special Edition 121231 | Astra Linux Special Edition (121231) | ✓ | 121231 · 1/1/1 | — |
| [V02](http://127.0.0.1:8080/api/v1/search/0c783eef-791c-41a3-8207-d4fb427f9357/trace) | ищу систему Astra Linux SE для рабочего места | Astra Linux Special Edition 121231 | Astra Linux Special Edition (121231) | ✓ | 121231 · 1/11/1 | — |
| [V03](http://127.0.0.1:8080/api/v1/search/30444fba-2d7a-4f19-b346-3c518bbaac51/trace) | Astra linux специальная версия в отдел кадров | Astra Linux Special Edition 121231 | Astra Linux Special Edition (121231) | ✓ | 121231 · 1/1/1 | — |
| [V04](http://127.0.0.1:8080/api/v1/search/568647c3-9944-477b-8e89-18783a9b5710/trace) | Microsoft Office Home and Business в нашу фирму | Microsoft Office Home and Business 2024 391338 | Microsoft Office 2024 для дома и бизнеса (391338) | ✓ | 391338 · 16/3/1 | — |
| [V05](http://127.0.0.1:8080/api/v1/search/0a348841-4aab-406d-8033-cf3fb199415a/trace) | у Майкрософт офис для дома и бизнеса на один компьютер | Microsoft Office Home and Business 2024 391338 | Ноутбук ASUS G16 G614P AMD Ryzen 9 8940HX (серый) (-498152) | I | 391338 · 1/7/1 | yes |
| [V06](http://127.0.0.1:8080/api/v1/search/72327428-7e77-4958-b32c-8c99417ec5e9/trace) | нужен набор Microsoft Office 2024 именно home business | Microsoft Office Home and Business 2024 391338 | Microsoft Office 2024 для дома и бизнеса (391338) | ✓ | 391338 · 2/1/2 | — |
| [V07](http://127.0.0.1:8080/api/v1/search/211c0630-332b-4af9-8aa2-db06ce2555e0/trace) | Касперский small office в небольшую компанию | Kaspersky Small Office Security 3761 | Kaspersky Small Office Security (3761) | ✓ | 3761 · 1/1/1 | — |
| [V08](http://127.0.0.1:8080/api/v1/search/7edf4ee2-0c2f-4725-84a3-7f1b5c590c1a/trace) | Kaspersky защита малого офиса нужна лицензия | Kaspersky Small Office Security 3761 | Kaspersky Small Office Security (3761) | ✓ | 3761 · 1/2/1 | — |
| [V09](http://127.0.0.1:8080/api/v1/search/03d25893-4800-414e-873e-cd84dc68d348/trace) | small office security от Касперского в филиал | Kaspersky Small Office Security 3761 | Kaspersky Small Office Security (3761) | ✓ | 3761 · 1/1/1 | — |
| [V10](http://127.0.0.1:8080/api/v1/search/b08d35b2-9a88-4c63-9c69-47d08c5e1b7f/trace) | нам КриптоПро CSP пятой версии для подписи | КриптоПро CSP 5.0 22268 | КриптоПро CSP TLS (385280) | K | 22268 · 2/1/1 | — |
| [V11](http://127.0.0.1:8080/api/v1/search/ccdf8441-d851-4602-86e6-58e91b8263ea/trace) | CSP 5.0 от Крипто Про в отдел документооборота | КриптоПро CSP 5.0 22268 | Программа КриптоПро CSP 5.0 (22268) | ✓ | 22268 · 1/1/1 | — |
| [V12](http://127.0.0.1:8080/api/v1/search/b5246b76-2a45-45d8-bfea-6534a9e747ad/trace) | CryptoPro CSP 5 для рабочей станции | КриптоПро CSP 5.0 22268 | Программа КриптоПро CSP 5.0 (22268) | ✓ | 22268 · 1/1/1 | — |
| [V13](http://127.0.0.1:8080/api/v1/search/b7e81d26-38e2-470b-966c-db1f3cb1b61f/trace) | хотим AnyDesk для подключения к сотруднику | AnyDesk 306539 | AnyDesk (306539) | ✓ | 306539 · 1/1/1 | — |
| [V14](http://127.0.0.1:8080/api/v1/search/a3471787-9a2c-4907-b80a-fad0a82bea06/trace) | эни деск удаленное управление на работе | AnyDesk 306539 | AnyDesk (306539) | ✓ | 306539 · 1/1/1 | — |
| [V15](http://127.0.0.1:8080/api/v1/search/7b0e3cb8-d9cf-4873-92a6-a1c67ca316b8/trace) | Anydesk доступ к экрану бухгалтера | AnyDesk 306539 | Экран Cactus Wallscreen CS-PSW-124X221 (-91919) | I | 306539 · 1/3/1 | yes |
| [V16](http://127.0.0.1:8080/api/v1/search/19b386c7-ab9d-4456-b99e-99b78b3b3597/trace) | у Киберпротекта нужен Кибер Бэкап для отдела | Cyberprotect backup family 173614/173615/442025/444870 | Кибер Бэкап Облачный (442025) | ✓ | 442025 · 1/1/1 | — |
| [V17](http://127.0.0.1:8080/api/v1/search/3fb93fa6-7d3e-4842-8ac6-e48077ff4691/trace) | Cyberprotect резервная копия данных филиала | Cyberprotect backup family 173614/173615/442025/444870 | Кибер Бэкап Облачный (442025) | ✓ | 442025 · 6/6/5 | — |
| [V18](http://127.0.0.1:8080/api/v1/search/df0ac191-fb9d-4788-b464-cf49b0f6d803/trace) | киберпротект бэкап стандартная версия в офис | Cyberprotect backup family 173614 | Кибер Бэкап Стандартная редакция (173614) | ✓ | 173614 · 1/1/1 | — |
| [V19](http://127.0.0.1:8080/api/v1/search/7b371484-6b58-4a62-95c0-4206feb81ae7/trace) | сканер вс от эшелона ищем для аудита | Эшелон СКАНЕР-ВС 46421 | Эшелон «СКАНЕР-ВС» (46421) | ✓ | 46421 · 1/1/1 | — |
| [V20](http://127.0.0.1:8080/api/v1/search/85a4fb47-6511-451d-8fc2-cfd2a6b4d626/trace) | НПО Эшелон нужна программа Сканер ВС | Эшелон СКАНЕР-ВС 46421 | Эшелон «СКАНЕР-ВС» (46421) | ✓ | 46421 · 1/1/1 | — |
| [V21](http://127.0.0.1:8080/api/v1/search/d745cb1b-46e5-45f0-8fbb-debfa36710ca/trace) | эшелон сканер-вс проверять сеть предприятия | Эшелон СКАНЕР-ВС 46421 | Эшелон «СКАНЕР-ВС» (46421) | ✓ | 46421 · 1/1/1 | — |
| [V22](http://127.0.0.1:8080/api/v1/search/8a428297-a6b3-4f72-bf0f-3ed80dc7c870/trace) | МТС Линк проводить встречи отделов | MTS Link meeting family 414326/447242/447243 | МТС Линк Стандарт (447242) | ✓ | 447242 · 1/1/1 | — |
| [V23](http://127.0.0.1:8080/api/v1/search/fcbdf937-5501-4ecc-94c1-9e1f32c77392/trace) | хотим совещания через мтс линк | MTS Link meeting family 414326/447242/447243 | МТС Линк Стандарт (447242) | ✓ | 447242 · 1/1/1 | — |
| [V24](http://127.0.0.1:8080/api/v1/search/a6b60683-dbb1-4d0e-bb84-d0bd8c98ca76/trace) | лицензия на онлайн переговоры от МТС Линк | MTS Link meeting family 414326/447242/447243 | МТС Линк Стандарт (447242) | ✓ | 447242 · 1/1/1 | — |
| [V25](http://127.0.0.1:8080/api/v1/search/c8966e41-9262-44ff-95d2-ab0ee1da123b/trace) | Positive Technologies MaxPatrol EPP для филиала | MaxPatrol Endpoint Protection Platform 437421 | PRO32 Endpoint Security Advanced (325675) | A | 437421 · 1/1/1 | yes |
| [V26](http://127.0.0.1:8080/api/v1/search/7fec938e-4c00-46d3-9a7d-5e6a28d42599/trace) | позитив текнолоджиз MaxPatrol защита станций | MaxPatrol Endpoint Protection Platform 437421 | ∅ | A | 437421 · 1/1/1 | yes |
| [V27](http://127.0.0.1:8080/api/v1/search/7c85b2e4-f530-4940-a681-3be5841cd79c/trace) | нужен MaxPatrol EPP от Positive Technologies для компьютеров | MaxPatrol Endpoint Protection Platform 437421 | PRO32 Endpoint Security Advanced (325675) | A | 437421 · 1/1/1 | yes |
| [V28](http://127.0.0.1:8080/api/v1/search/dc83fe6a-2f0d-4e51-96d6-ab12e46857a7/trace) | Microsoft 365 семейная версия домой | Microsoft 365 Family 165034 | Microsoft 365 Family (для семьи) (165034) | ✓ | 165034 · 5/1/1 | — |
| [V29](http://127.0.0.1:8080/api/v1/search/268f000e-c3a9-472b-a2b0-1d496a072aa9/trace) | домашняя подписка для семьи на майкрософт 365 | Microsoft 365 Family 165034 | Microsoft 365 Family (для семьи) (165034) | ✓ | 165034 · 1/1/1 | — |
| [V30](http://127.0.0.1:8080/api/v1/search/152d1f36-b363-493b-8468-2bfbbaa5517e/trace) | Microsoft 365 Family на семейные компьютеры | Microsoft 365 Family 165034 | Ноутбук ASUS G16 G614P AMD Ryzen 9 8940HX (серый) (-498152) | I | 165034 · 1/1/1 | yes |
| [T01](http://127.0.0.1:8080/api/v1/search/040b546d-b5ad-40a0-ab32-c340ed4303eb/trace) | почта организации на нашем домене | Hosted business mail or mail server | ∅ | N | 422088 · –/–/– | yes |
| [T02](http://127.0.0.1:8080/api/v1/search/55ce0db4-c51a-4568-8169-97b652d79f6c/trace) | пакет для обработки таблиц и набора писем | Office productivity suite | ∅ | N | 391338 · –/–/– | yes |
| [T03](http://127.0.0.1:8080/api/v1/search/e4a4bd76-e11a-490f-9a02-08fbacbb3d22/trace) | антивирус на рабочие места в отдел продаж | Endpoint antivirus | PRO32 Office Security Base (368980) | ✓ | 368980 · –/17/35 | — |
| [T04](http://127.0.0.1:8080/api/v1/search/0794f262-1e39-4a16-ad21-17833ba10d20/trace) | канал впн до головного офиса | VPN software or gateway | ∅ | I | 52577 · –/–/– | yes |
| [T05](http://127.0.0.1:8080/api/v1/search/ac7e5226-732c-48ff-aba4-330384a32181/trace) | вести бухгалтерский учет в маленькой фирме | Bookkeeping product, or explicit relevant unavailability | ∅ | N | 257258 · –/4/13 | yes |
| [T06](http://127.0.0.1:8080/api/v1/search/2b2248e4-b9cd-467c-8f57-f355da0ada80/trace) | общаться с филиалом по видеосвязи | Video meeting software/service | ∅ | K | 435450 · –/20/23 | yes |
| [T07](http://127.0.0.1:8080/api/v1/search/8e6c1891-42ba-4e20-a688-ddd053e45f54/trace) | подключаться к экрану коллеги из дома | Remote desktop control | Экран Cactus Wallscreen CS-PSW-124X221 (-91919) | I | 306539 · –/–/– | — |
| [T08](http://127.0.0.1:8080/api/v1/search/739cb21b-1e9c-4d98-be97-72d0577dd21e/trace) | защита от вирусов для офисных станций | Endpoint antivirus | ∅ | K | 368980 · –/1/7 | yes |
| [T09](http://127.0.0.1:8080/api/v1/search/b02a6be5-908b-4bb0-9542-e4ed8afea033/trace) | сохранять резервные копии серверов ночью | Server backup software | ∅ | N | 45858 · 6/26/8 | yes |
| [T10](http://127.0.0.1:8080/api/v1/search/9dfc513e-2018-4c73-86c9-668e763fa6ee/trace) | подписание договоров электронной подписью | Document signing software or CSP | ∅ | K | 113885 · –/2/14 | yes |
| [T11](http://127.0.0.1:8080/api/v1/search/ec7997ab-b474-46c7-ab52-3f7b64ba5d8c/trace) | составлять чертежи деталей в 3д | Mechanical 3D CAD | ∅ | K | 186429 · –/16/31 | yes |
| [T12](http://127.0.0.1:8080/api/v1/search/ba18e5a6-a69f-40ea-a724-20ad4a557ce6/trace) | отслеживать складские запасы магазина | Stock and inventory management | ∅ | K | 67907 · –/7/23 | yes |
| [T13](http://127.0.0.1:8080/api/v1/search/d7a4b6a8-eb4b-426f-b226-a7770243a8c5/trace) | почтовый сервер в свой датацентр | Self-hosted mail server | Почтовый сервер Tegu (354934) | ✓ | 354934 · 2/9/5 | — |
| [T14](http://127.0.0.1:8080/api/v1/search/0c64dc60-f84e-4326-8b4c-4e891a0bd779/trace) | офисный софт для презентаций и текстов | Office productivity suite | ∅ | K | 391338 · –/33/61 | yes |
| [T15](http://127.0.0.1:8080/api/v1/search/16380baa-0fa5-450e-94a4-db4ff0f01847/trace) | купить дисплей для настольного компьютера | Desktop monitor | Ноутбук ASUS G16 G614P AMD Ryzen 9 8940HX (серый) (-498152) | I | -534436 · –/6/10 | — |
| [T16](http://127.0.0.1:8080/api/v1/search/55135422-035a-415f-817c-c6cd5cbf44f2/trace) | нужен лазерный принтер секретарю | Laser printer or laser MFP | Принтер TSC MH341Т (-432667) | K | -514957 · 2/1/1 | — |
| [T17](http://127.0.0.1:8080/api/v1/search/f33f50c9-0002-42b8-a53b-3114c2b5a639/trace) | ноутбук для сотрудника отдела кадров | General purpose or business notebook, exclude gaming | Ноутбук HP Inc. ProBook 440 G11 8Z4M8AV Intel Core Ultra 5 125U (серебристый) (-489135) | ✓ | -489135 · 59/35/19 | — |
| [T18](http://127.0.0.1:8080/api/v1/search/29ce5e79-728b-4a4a-8668-7a43701dd720/trace) | стойка не нужна нужен стоечный сервер | Rack server, exclude rack enclosure | ∅ | K | -467607 · –/46/86 | yes |
| [T19](http://127.0.0.1:8080/api/v1/search/40ac6396-f19d-4bd7-824f-39382936e41d/trace) | бесперебойник для серверного шкафа | UPS hardware, exclude battery-only and accessories | NativeRest (388032) | N | -509938 · –/–/– | — |
| [T20](http://127.0.0.1:8080/api/v1/search/f94e4dd8-46a1-4ac9-bbfb-09e26ea757c5/trace) | приложение чтобы бухгалтер подключался к удаленному рабочему столу | Remote desktop control | ∅ | K | 120894 · –/4/14 | yes |

| Earliest evidenced stage | Brand (7 misses) | Vendorless (17 misses) |
|---|---:|---:|
| N · normalization/correction | 0 | 5 |
| I · intent, purpose or named brand | 3 | 3 |
| Retrieval alone | 0 | 0 |
| K · fusion/ranking | 1 | 9 |
| A · assembly/display | 3 | 0 |

V05/V15/V30 treat the screen or computer as the purchase despite a brand anchor. V10 plans the correct CSP second. V25–V27 plan the named MaxPatrol first, then lose it during default-new SKU selection. T01 turns mail into soil, T02 chooses the wrong layout, T05 alters the bookkeeping verb, T09 turns copies into copiers and T19 lemmatizes the UPS noun into an unrelated verb. T04 lacks VPN scope, T07 treats a screen as the product, T15 treats a computer as the product. T16's dense rank-one laser printer loses to thermal-transfer hardware. Stage counts describe the first demonstrated problem; additional failures may coexist.

### Admission and buyer latency by stratum

| Independently observable signal | Brand: flagged good / bad (23 / 7) | Vendorless: flagged good / bad (3 / 17) |
|---|---:|---:|
| Empty main group | 0 / 1 | 0 / 13 |
| Fewer than four priced matches | 5 / 2 | 1 / 14 |
| Named supplier conflicts with first displayed supplier | 0 / 5 | 0 / 0 |
| Resolved category differs from first displayed leaf | 0 / 0 | 0 / 0 |
| Applied correction changes a dictionary-known Cyrillic normalized token | 4 / 0 | 0 / 5 |
| Relative top-two family RRF margin ≤5% | 19 / 5 | 2 / 8 |
| Confidence <0.85 | 21 / 7 | 2 / 17 |
| Combined rules-result gate, before the planned search improvements | **0 / 6** | **0 / 13** |

Offline admission estimate used no expected labels as inputs. Longest contiguous unambiguous normalized vendor name/slug from the catalog establishes the brand. Fire for empty, wrong supplier/category, or a known-word change without an independent anchor (matching supplier or first family in both indices equals the displayed lead). Detect known-word changes by comparing `normalize(raw)` tokens with the traced normalized tokens if a correction was reported, using pymorphy3 on the changed input span. Veto explicit SKU constraints, nonempty all-unavailable planned pools and absence of grounding candidates. Category leaves suffice here (zero conflicts); use descendant-aware checks in production. Runtime adds reviewed capability conflicts where available. Rates are a replay estimate on today's outputs (19/50), distinct from the zero actual model calls during baseline. V10 and four nonempty vendorless errors escaped this gate. G6 must publish this table again after fixing rules; switching on the model is no guarantee of correctness.

Current synchronous API repeats on the rebuilt stand, both fresh, fast-tier `gpt-6.1-terra`, no cached calls, costs unreported:

| Trace | Step / disposition | Wall task ms | Input/output tokens | Buyer outcome |
|---|---|---:|---:|---|
| [V15](http://127.0.0.1:8080/api/v1/search/98571294-107f-496d-9506-a562b5431ab6/trace) | intent refinement, accepted | 8,043 | 9,118 / 73 | AnyDesk first, whole HTTP 10.66 s; earlier rules returned a screen in 284 ms. |
| [T01](http://127.0.0.1:8080/api/v1/search/1374f254-9c03-49f2-9549-91dd62d5261b/trace) | intent refinement, accepted | 4,561 | 9,245 / 34 | Rules empty in 125 ms. |
| T01, same trace | candidate judge, accepted | 8,476 | 9,022 / 149 | Still empty after 13.16 s. |

Progressive delivery is a design projection. The first-version HTTP p95 proxy is 426 ms for brand and 314 ms for vendorless needs; browser paint, network and staff-visible second-version timing require G0/G6 instrumentation. Adding 6,000 ms only to the 6 and 13 flagged requests gives the terminal p95s in the first table. If each admitted search uses its whole **15 s refinement deadline**, terminal p95 under the same calculation is 15.38 s and 15.16 s, respectively. The buyer can use the first version throughout. The earlier 8 s proposal would have cut off the successful V15 transaction. Choose 15 s for the prototype, one bounded rewrite/retrieval iteration, and record actual end-to-end timing from submit to both renders. A timeout or failed check terminates at the initial version with an explicit reason.

### Agent trace and graph evidence

The five-step trace contract, tools and UI are specified in plan G3. Publish original query, grounded rewrite, before/after IDs, category and SKU evidence, timing and verdict on one search ID; a skipped or failed step has its own status. This gives staff a replayable explanation of both an accepted revision and an unchanged response.

For vendor-origin coverage the earlier 32-pair audit supplies **candidates** for two scoped desktop-suite analogs (one source), zero vendor-attested logical complements, four scoped compatibility pairs (four sources), and four richer editions (four sources), from 11,446 families. Vendor/registry URL and a supporting passage are required to serve these as vendor backed. These counts measure the bounded reviewed examples; avoid extrapolating to catalog-wide coverage. The independent catalog and model tests below measure all four kinds within their own candidate pools.

#### Catalog-origin audit (28 November 2026)

The feed reader in `backend/src/app/adapter/feed/yml.py:44,93` reconstructed 11,446 families, equal to the stand's GET catalog total. Of these, 8,431 had an available SKU priced above zero (`domain/catalog.py:42`). Generate ordered, distinct family pairs with both endpoints in that subset. The exact rules tested were:

| Rule / proposed kind | Method on bundled 25 November feed | Directed proposals | Distinct sources / 8,431 |
|---|---|---:|---:|
| A / analog | Same exact category ID, both software | 151,598 | 1,776 (21.07%) |
| C / complements | Cartesian product of source and destination categories for the ten entries in `backend/data/upsell_rules.json`; evidence for the *family assignment* is feed-derived, the category mapping has separate briefing/team provenance | 4,002 | 213 (2.53%) |
| E / richer_edition | Same vendor, category, and case-folded family name after replacing whole-word edition token with a placeholder; Standard/стандартная/стандартный → Advanced/Professional/Enterprise/расширенная/расширенный | 10 | 10 (0.119%) |
| P / compatible | For each software family other than 286676, propose Windows 11 Pro (286676) if a priced offer description matches case-insensitive `Платформа:\s*[^•<]{0,50}\bWindows\b`. Deliberately broad native desktop-platform candidate screen | 1,218 | 1,218 (14.45%) |
| X / compatible | Current structured-attribute coverage on C pairs, accepting any pair of priced SKUs meeting all source dimensions with at least OS/platform | 2 | 2 (0.024%) |

P and X together yield 1,220 **pairs** (different targets); source counts can overlap. These are raw yields without review. P is one OS target only. E misses many naming conventions. The feed and representative offers can be inspected by IDs via `backend/data/feed/catalog.xml.gz` (`group_id` is the software family, `offer/@id` the SKU). The following 32 are actual outputs of these rules, hand-picked to challenge semantic errors and missing evidence across four equal strata. The judgments use only the feed and the declared logical category rule, not model output or vendor research. “Accept” is limited to the scope stated, “reject” is a wrong assignment, “hold” lacks sufficient evidence. Product-line edition ordering here means a *catalog-listed tier*, with no assertion of individual feature inclusion.

| Rule | Feed family IDs, from → to | Decision and feed evidence |
|---|---|---|
| A | 4115 → 3707 | Accept. Dr.Web Mail and Kaspersky Security для почтовых серверов protect mail servers. |
| A | 4143 → 3723 | Accept. Dr.Web Gateway and Kaspersky Security для интернет-шлюзов serve gateway protection. |
| A | 329406 → 3953 | Accept for endpoint protection. PRO32 Endpoint Security Standard and Kaspersky Endpoint Security Standard list the same deployment job. |
| A | 344905 → 173614 | Accept for backup. Хайстекс Акура резервное копирование and Кибер Бэкап Standard are options for that task. |
| A | 4069 → 4115 | Reject. Dr.Web Desktop protects a client, Mail protects a server. |
| A | 4069 → 4022 | Reject. Kaspersky extended support is a service. |
| A | 173614 → 301727 | Reject. MobileTrans transfers phone data, unlike operational backup. |
| A | 391344 → 391350 | Reject. Project scheduling and Visio diagramming share the Office category but differ in purpose. |
| C | 391338 → 4069 | Accept. Office Home & Business workstation plus desktop endpoint protection (1145→650). |
| C | 306539 → 4069 | Accept. AnyDesk workstation plus endpoint protection (327030→650). |
| C | 414326 → 4069 | Accept. МТС Линк participant workstation plus endpoint protection (7388→650). |
| C | 4069 → 173614 | Accept. A workstation security deployment can benefit from backup for recovery (650→1033). |
| C | 391335 → 4022 | Reject. Office Home does not make a Kaspersky support contract applicable. |
| C | 414326 → 4115 | Reject. Joining a meeting gives no reason to protect a mail server. |
| C | 40067 → 4069 | Hold. Ozeki SMS Gateway falls in communications, but the stored reason concerns meeting participants. |
| C | 330309 → 239661 | Reject. Рутокен documentation has no workload for Paragon VM Backup for ESX. |
| E | 329406 → 325675 | Accept as listed tier only. PRO32 Endpoint Security Standard → Advanced, exact product line. |
| E | 3953 → 3935 | Accept as listed tier only. Same Kaspersky Endpoint Security для бизнеса base and Стандартный → Расширенный. |
| E | 173614 → 173615 | Accept as listed tier only. Кибер Бэкап explicitly calls each an edition, Стандартная → Расширенная. |
| E | 68512 → 68516 | Accept as listed tier only. LanAgent Standard → Enterprise, target SKU title also names DLP. |
| E | 69434 → 69420 | Accept as listed tier only. Postgres Pro Standard and Enterprise name the same line; first feed positions both license an x86 core. |
| E | 391344 → 391341 | Accept as listed tier only. Microsoft Project Standard and Professional both explicitly say 2024. |
| E | 391350 → 391347 | Accept as listed tier only. Microsoft Visio Standard and Professional both explicitly say 2024. |
| E | 445244 → 445245 | Accept as listed tier only. Joint Standard → Advanced, both first priced SKU titles describe an annual licence. |
| P | 299386 → 286676 | Accept for SKU 375680 only. DemoCreator Windows business licence explicitly lists Windows 11 Pro. |
| P | 165034 → 286676 | Accept for OS family only. Microsoft 365 Family SKU 195981 lists Windows 11; OS Pro-specific functions and business licensing unproven. |
| P | 172616 → 286676 | Accept for OS family only. КОМПАС-3D HOME SKU 512893 explicitly lists Windows 11 and a personal-use customer. |
| P | 391338 → 286676 | Hold. Office 2024 SKU 473582 lists generic Windows, without a version. |
| P | 4022 → 286676 | Reject. Kaspersky SKU 5188 is a support certificate, not an installable application. |
| P | 124091 → 286676 | Reject as a desktop installation. SKU 130063 is Office 365 mailbox protection; its generic Windows field does not establish a local client installation. |
| X | 121231 → 406074 | Hold. Astra Linux SKU 482091 is a support certificate, RuBackup OneClick 491290 is a PC licence; the only matched value is x86-64. |
| X | 165644 → 406074 | Hold. РЕД ОС SKU 447373 concerns server technical support, same RuBackup PC SKU matches x86-64 only. |

Catalog challenge sample: analog 4 accepted / 4 rejected / 0 held, complements 4/3/1, richer edition 8/0/0 **as tier labels only**, compatible 3/2/3. Total 19/32 accepted, 9/32 clear errors (28.1%), 4/32 held (12.5%); unrestricted publication would serve 13/32 wrong or unsupported (40.6%). No confidence interval or population extrapolation is warranted for chosen examples. For a claim of added functionality all eight E rows require supplemental evidence; do not show the specific benefit based on a tier token.

Eligible catalog analogs require a shared narrow task and matching deployment role, with explicit add-on/support exclusions. Use “Альтернатива для [задача] · по каталогу”. Complements require a source and target that both fit the rule's buyer scenario; use “Дополнит решение · по каталогу”. Editions must agree on vendor, line, release and role, use “Старшая редакция по названию в каталоге”, and expose the actual title. A compatible catalog edge must carry both SKU IDs, a named platform/version, and its exact field; recheck applicability (including host vs guest, server vs client and purchase mode) at serving. Use “В карточке указана [ОС/версия]”; generic platform and architecture-only matches are held. A reviewer approval does not turn a catalog claim into a vendor claim. Catalog labels carry origin, rule ID, feed digest and relevant offer IDs; no fabricated vendor URL. Never turn catalog compatibility into a vendor guarantee or promotion into a verified SKU match.

#### Model-origin audit (28 November 2026)

On 28 November 2026, selected 44 families (42 with a buyable offer) from the 11,446-family feed. The purposive sample covers endpoint products and exceptions, mail servers and add-ons, VPN versus remote desktop, backup, OS, office suites, paired editions and unrelated controls. The prompt included only each family ID, name, vendor slug, category label/ID, available offer count, and the first 210 characters of one example description. It requested up to nine proposals per kind, allowed abstention, and required a feed-grounded reason. Inputs came from the pinned `backend/data/feed/catalog.xml.gz` catalog view. The test did not call search, write to storage, or exercise a request-time model.

The offline pipeline should supply a bounded list of shortlisted families and validate all returned endpoints, direction, duplicate identities and kind-specific facts. Use additional SKU checks before claiming any current offer is compatible. Same category or same operating-system text alone cannot establish interoperability or a common task. A newer product name, larger number, or token `Pro` alone does not establish an upgrade. Record prompt/schema version, catalog snapshot digest, provider/model, reason, reviewer status and optional evidence for each candidate. Until reviewed, edges stay out of the published graph. Publish reviewed model edges as “suggested by the model, reviewed against the catalog”, with model provenance independent of the vendor and catalog tiers. Observed coverage is a lower bound from 44 chosen families, not a random-sample estimate or proof of unseen graph accuracy.

| Call | Requested model | Wall time | Usage | Result |
| --- | --- | ---: | --- | --- |
| One local Codex CLI invocation, read-only, ephemeral, JSON schema | `gpt-6.2-sol`, low | 51.20 s | 23,089 input, 0 cached, 2,316 output, 76 reasoning output | 32 structured proposals, eight per kind. The event stream returned token counts and did not echo the served model ID. No assistant tool call was emitted. |

Schema output and offline identity screening accepted 32/32 for review. All endpoint IDs occur in the supplied shortlist, no pair is a self edge, and all `(from, to, kind)` keys are unique. The 32 proposals use 29 unique unordered endpoint pairs across kinds. On overlap in the buyer view, render one card per target and select one supported reason for that block. The manual audit below compares the proposals against feed family names, categories, sample offer facts and, where necessary, additional offers in the same pinned feed. “Pass” means the edge is defensible at family level and can be shown with its model provenance and qualifier, subject to SKU constraints. “Hold” means the feed does not support the needed claim. “Wrong” means the feed contradicts the proposed family relation itself.

| Kind | Proposals | Pass | Hold | Wrong | Directed source coverage after review |
| --- | ---: | ---: | ---: | ---: | ---: |
| Compatible | 8 | 4 | 4 | 0 | 2/44 sampled, 2/11,446 feed |
| Complements | 8 | 4 | 4 | 0 | 3/44 sampled, 3/11,446 feed |
| Richer edition | 8 | 6 | 2 | 0 | 5/44 sampled, 5/11,446 feed |
| Analog | 8 | 8 | 0 | 0 | 8/44 sampled, 8/11,446 feed |
| Overall | 32 | 22 | 10 | 0 | 12/44 sampled, 12/11,446 feed |

The observed contradiction rate was 0/32. The acceptance rate was 22/32 and the practical publication rejection rate was 10/32. The purposive pool overrepresents useful product lines, output pairs reuse families, and the model was allowed to abstain. These figures cannot be used to estimate whole-feed edge accuracy, incremental coverage over the catalog and vendor tiers, or compatibility rates for specific SKUs.

| Kind | From → to family IDs | Review | Feed fact and limitation |
| --- | --- | --- | --- |
| compatible | 16940 → 17067 | Pass | Named MDaemon backend and explicitly named MDaemon Connector for Outlook, subject to connector and Outlook release support. |
| compatible | 16940 → 17104 | Pass | Named MDaemon server and MDaemon ActiveSync add-on, entitlement and device support unverified. |
| compatible | 16940 → 367165 | Pass | Messaging Server and same-vendor MDaemon Antivirus, subject to supported server release. |
| compatible | 394683 → 17067 | Hold | Short MDaemon label does not establish the backend version or eligibility of these SKUs. |
| compatible | 394683 → 17104 | Hold | Short MDaemon label plus ActiveSync does not identify server edition or entitlement. |
| compatible | 394683 → 367165 | Hold | Generic MDaemon base label leaves the intended integration unclear. |
| compatible | 22268 → 385280 | Pass | Same CSP line, TLS explicitly looks like a license extension in the feed. Match base release and entitlement before asserting SKU compatibility. |
| compatible | 10790 → 211009 | Hold | Authoring and server share StyleVision branding, but feed cannot establish accepted artifacts or release compatibility. |
| complements | 16940 → 367165 | Pass | Mail malware screening adds a distinct named function to the MDaemon workflow, version checks still apply. |
| complements | 16940 → 17104 | Pass | ActiveSync adds a distinct sync function to the MDaemon workflow. |
| complements | 10790 → 211009 | Hold | The provided authoring offer is support, and the exact server execution workflow lacks feed evidence. |
| complements | 121231 → 406074 | Hold | Astra and RuBackup share a vendor slug, but the feed slice does not establish the RuBackup workloads or supported Astra OS versions. |
| complements | 4069 → 4092 | Pass | Dr.Web desktop and Windows Server suites address distinct hosts in the same organizational deployment. |
| complements | 4092 → 4115 | Hold | Generic server and mail-specific security could overlap. Mail platform and distinct need are unknown. |
| complements | 391338 → 391350 | Pass | Visio Standard adds dedicated diagramming alongside the Office suite. No embedded document claim. |
| complements | 286676 → 277036 | Hold | Backup is an additive function, but Handy Backup only lists broad Windows support in the example, so Windows 11 suitability needs evidence. |
| richer edition | 310176 → 286676 | Hold | Windows 11 Home and Pro labels indicate a tier pair, but the supplied Home offer lists Windows 10. Verify the SKU identity before seeding. |
| richer edition | 391335 → 391338 | Pass | Same Office 2024 line, Home and Business adds business-use positioning. Application or feature differences need separate evidence. |
| richer edition | 391350 → 391347 | Pass | Visio Standard and Professional 2024 are named tiers. The feed does not enumerate added features. |
| richer edition | 3953 → 3935 | Pass | Standard and Advanced are named editions of the same Kaspersky business endpoint line. |
| richer edition | 3935 → 419620 | Hold | “Advanced Plus” shares the line but lacks concrete differences versus Advanced. Example offer terms differ. |
| richer edition | 3953 → 419620 | Pass | Named Standard versus Advanced Plus in the same line. Limit recommendation to tier comparison and verify included modules. |
| richer edition | 173614 → 173615 | Pass | Same Cyber Backup line, explicit Standard and Advanced. Avoid implying Advanced covers every platform cited for Standard. |
| richer edition | 329406 → 325675 | Pass | PRO32 Endpoint Security Standard and Advanced identify the line and tier. Node count is a separate constraint. |
| analog | 16940 → 354934 | Pass | MDaemon and Tegu have mail-server offerings. Tegu has both a renewal example and a full-license SaaS SKU, which does not establish equivalent deployment. |
| analog | 391338 → 414853 | Pass | Office suite alternatives at family level. MyOffice is unavailable in this snapshot and cannot fill a buyable slot. |
| analog | 52577 → 61018 | Pass | LirVPN has a server SKU and MagPro has a gateway SKU, so compare the overlapping secure-networking role. No protocol or GOST equivalence claim. |
| analog | 306539 → 33846 | Pass | Both perform remote desktop access. Compare endpoint roles and supported operating systems separately. |
| analog | 173614 → 277036 | Pass | Both perform backup. Check workload, backup target and restore scope. |
| analog | 3953 → 329406 | Pass | Both are organizational Windows endpoint protection families. Entitlements differ. |
| analog | 4069 → 437421 | Pass | Similar endpoint protection task. Every available MaxPatrol offer in this snapshot is a renewal, so the card must show that restriction. |
| analog | 3761 → 368980 | Pass | Both address office endpoint security. Check security features and node limitations. |

Source details for edge review are anchored by family IDs in the pinned feed. Example offers corroborate [Tegu renewal](https://store.softline.ru/mbklab/tegu-ent-ext-431524/), [Tegu full SaaS license](https://store.softline.ru/mbklab/tegu-ent-saas1-527026/), [LirVPN server license](https://store.softline.ru/lissisoft/-116022/), [MagPro central gateway license](https://store.softline.ru/cryptocom/-446452/), [restricted MaxPatrol license](https://store.softline.ru/positive-technologies/pt-mxepp-ep-1-50-531243/), [StyleVision support](https://store.softline.ru/altova/ve-m1-c001-13576/) and [StyleVision Server licensing](https://store.softline.ru/altova/z26z-k001-s1-514706/). Links identify feed offers. Vendor compatibility certification requires the separate vendor tier.

**Implementation rule.** Let `backend/src/app/usecase/import_relations.py:ImportRelations.execute` consume a versioned candidate/review artifact in one validated transaction. Use a separate offline script for model generation through the existing `LanguageModel` task port, with only bounded feed facts and a strict output schema. Add `backend/src/app/domain/relations.py:validate_relation` to enforce immutable endpoints/kind, per-kind compatibility prerequisites, explicit complementary roles, directed same-line edition hierarchy, and analog task match with add-on and licensing exclusions. Use the established `domain/substitution.py:same_task,same_product_line,addon_mismatch` predicates where they recognize the catalog records, and explicit reviewed role evidence elsewhere. An unsupported category/edition inference goes to hold. Require reviewer approval, model provenance and reason for insertion/promotion to the model tier. A model edge can never grant a purchase mode, change verified compatibility, or override a stronger tier. A checked-in reviewed seed supports model-off startups without live generation. For rollout measure new unique source coverage per kind after rank/dedupe, capture all review dispositions, and preserve the original audit separately.

For all three tiers report unique source-family coverage for each kind and the final union after deduplication. The sampled model approval rate is conditional on the 44-family prompt. The full-feed pass, reachable approved families and overlap between tiers remain implementation measurements. A graph run visits all 11,446 families including unavailable entries, records zero-edge families and emits only supportable directed claims.
