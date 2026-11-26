import json

from fill_observations import CaseAudit
from fill_report import Metrics, PreviousSummary

from app.domain.evaluation import Ratio


def cell(value: object) -> str:
    return str(value).replace("|", "&#124;").replace("\n", " ")


def fraction(value: Ratio) -> str:
    if value.value is None:
        return f"{value.numerator}/{value.denominator}, доля не определена"
    return f"{value.numerator}/{value.denominator} ({value.value:.1%})"


def render_report(
    cases: list[CaseAudit], metrics: Metrics, previous: PreviousSummary, date: str, artifact: str
) -> str:
    lines = [
        "## Прогон E1b. Заполнение первых четырёх мест",
        "",
        (
            f"{date} UTC · гибридный поиск в Compose, оценочный HTTP-метод, без LLM. "
            "Проверка на замороженном наборе [eval-set-v1](../backend/benchmarks/eval-set-v1.json). "
            f"[Результаты по запросам и трассировка]({artifact})."
        ),
        "",
        "| Метрика | Умный поиск, прогон 1 | Умный поиск, E1b |",
        "| --- | --- | --- |",
        (
            f"| Четыре разных семейства в каждой группе | {fraction(previous.filled)} | "
            f"{fraction(metrics.filled)} |"
        ),
        f"| Пустая выдача | {fraction(previous.empty)} | {fraction(metrics.empty)} |",
        (
            f"| Приемлемое семейство в первых четырёх | Роли не записывались | "
            f"{fraction(metrics.acceptable)} |"
        ),
        (
            f"| Сопутствующие места с подтверждением | Роли не записывались | "
            f"{fraction(metrics.compatibility)} |"
        ),
        (
            f"| Нехватка точных совпадений и замен | Роли не записывались | "
            f"{fraction(metrics.priced_shortfall)} |"
        ),
        (
            f"| Поиск без доступного точного совпадения или замены | Роли не записывались | "
            f"{fraction(metrics.failed)} |"
        ),
        (
            f"| Ошибки получения ответа | 0/{previous.filled.denominator} | "
            f"{fraction(metrics.errors)} |"
        ),
        f"| Ответы с нарушениями | — | {fraction(metrics.violations)} |",
        "",
        "Места в первых четвёрках по ролям, число из всех показанных мест:",
        "",
    ]
    roles = {
        "exact": "Точные совпадения",
        "replacement": "Замены",
        "complement": "Сопутствующие товары",
        "unpriced": "Без цены или наличия",
        "unknown": "Неизвестная роль",
    }
    total_slots = sum(metrics.slots_by_role.values())
    lines.extend(
        f"- {label} — {metrics.slots_by_role[key]}/{total_slots}" for key, label in roles.items()
    )
    lines.extend(["", *render_complements(cases), "", *render_cases(cases)])
    return "\n".join(lines)


def render_complements(cases: list[CaseAudit]) -> list[str]:
    lines = ["### Пары сопутствующих товаров", ""]
    pairs = [
        (case, group, pair) for case in cases for group in case.groups for pair in group.complements
    ]
    if not pairs:
        return [*lines, "В первых четвёрках сопутствующих товаров нет."]
    lines.extend(
        [
            (
                "| Запрос и группа | Место | Семейство/позиция источника → цели | Правило | "
                "Совпавшие характеристики | Подтверждение |"
            ),
            "| --- | ---: | --- | --- | --- | --- |",
        ]
    )
    for case, group, pair in pairs:
        reason = pair["compatibility"]
        proof = dict(reason) if reason is not None else {}
        matched = proof.get("matched", {})
        source_offer = (
            f"{proof.get('source_family_id', '—')}/{proof.get('source_position_id', '—')}"
        )
        target_offer = f"{pair['family_id']}/{pair['position_id']}"
        verified = "да" if pair["verified"] else "нет"
        lines.append(
            f"| {cell(case.query)} · {cell(group.label)} ({group.category_id}) | {pair['slot']} | "
            f"{source_offer} → {target_offer} | {cell(proof.get('rule_reason') or '—')} | "
            f"{cell(json.dumps(matched, ensure_ascii=False))} | {verified} |"
        )
    return lines


def render_cases(cases: list[CaseAudit]) -> list[str]:
    lines = [
        "<details>",
        "",
        "<summary>Первые четыре места по запросам и группам</summary>",
        "",
        (
            "| Запрос | Группа и категория | Семейство/позиция и роль в порядке показа | "
            "Разных семейств | Точных и замен с ценой | Приемлемые | Нарушения и ошибки |"
        ),
        "| --- | --- | --- | ---: | ---: | --- | --- |",
    ]
    for case in cases:
        label = f"{cell(case.id)} · {cell(case.query)}"
        if case.error or not case.groups:
            status = f"{case.status} · {cell(case.error)}" if case.error else "пусто"
            lines.append(f"| {label} | — | — | 0 | 0 | — | {status} |")
        if case.violations:
            lines.append(
                f"| {label} | Ответ | — | — | — | — | {cell(', '.join(case.violations))} |"
            )
        for group in case.groups:
            slots = ", ".join(
                f"{slot['family_id']}/{slot['position_id']} {slot['role']}" for slot in group.slots
            )
            hits = ", ".join(map(str, group.acceptable_hits))
            lines.append(
                f"| {label} | {cell(group.label)} ({group.category_id}) | {cell(slots or '—')} | "
                f"{group.distinct_families} | {group.priced_matches} | {hits or '—'} | "
                f"{cell(', '.join(group.violations) or '—')} |"
            )
    return [*lines, "", "</details>"]
