import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import TypedDict, cast

from metrics import METRICS, Evaluation, aggregate, compare
from observations import Engine, Inputs

ENGINES: tuple[Engine, ...] = ("smart", "baseline", "store")
LABELS = {"smart": "Гибридный", "baseline": "BM25", "store": "Магазин"}
GROUPS = {
    "overall": "Все",
    "organizer": "Заказчик",
    "variant": "Варианты",
    "edge": "Пограничные",
    "missing": "Отсутствующие товары",
    "ambiguous": "Неоднозначные",
}


class RatioData(TypedDict):
    numerator: int
    denominator: int
    eligible: int
    value: float | None


class LatencyData(TypedDict):
    median: float | None
    p95: float | None
    sample_size: int


class Comparison(TypedDict):
    delta: float | None
    paired_cases: int
    regressions: list[str]


def format_ratio(metric: object, slots: int) -> str:
    data = cast(RatioData, metric)
    count = data["denominator"] // slots
    coverage = f"{count}/{data['eligible']} запр."
    value = data["value"]
    if value is None:
        return f"— ({coverage})"
    return f"{value:.1%} ({data['numerator']}/{data['denominator']}; {coverage})"


def format_latency(metric: object) -> str:
    data = cast(LatencyData, metric)
    median = data["median"]
    p95 = data["p95"]
    if median is None or p95 is None:
        return "—"
    return f"{median:.1f} / {p95:.1f} (n={data['sample_size']})"


def escape_cell(value: str) -> str:
    return value.replace("\n", " ").replace("|", "&#124;").replace("<", "&lt;")


def per_case_issues(row: Evaluation, engine: Engine) -> str:
    observation = row.observations[engine]
    if observation.status != "ok":
        return escape_cell(f"{observation.status} {observation.error or ''}".strip())
    score = row.scores[engine]
    issues = []
    for metric in METRICS:
        if not metric.eligible(row.case):
            continue
        value = metric.read(score)
        if value is None:
            issues.append(f"{metric.label} — нет данных")
        elif metric.key == "precision_at_4" and value < min(4, len(row.case.acceptable)):
            issues.append(f"допустимых {value} из {min(4, len(row.case.acceptable))}")
        elif metric.key != "precision_at_4" and value != (metric.direction == 1):
            issues.append("пусто" if metric.key == "empty" else f"{metric.label} — нет")
    if (
        not score.four_available
        and engine != "store"
        and not any(group.shortfall > 0 for group in observation.groups)
    ):
        issues.append("нет отметки о нехватке")
    if row.case.clarifications and observation.ambiguous is not None:
        expected = ", ".join(str(group["category_id"]) for group in row.case.clarifications)
        offered = ", ".join(
            str(group.category_id or "без категории") for group in observation.groups
        )
        issues.append(f"ожидались [{expected}]; группы [{offered}]")
    return ", ".join(issues) or "—"


def render_report(
    evaluations: list[Evaluation],
    summaries: dict[Engine, dict[str, dict[str, object]]],
    comparisons: dict[Engine, dict[str, dict[str, object]]],
    inputs: Inputs,
    started: datetime,
    run: int,
    model: str,
) -> str:
    lines = [
        f"## Поисковая выборка. Прогон {run}",
        "",
        (
            f"Начало прогона в UTC — {started.isoformat(timespec='seconds')}. Режим гибридного поиска — "
            f"{model}. BM25 использует названия и описания. Прогон отправил по одному анонимному "
            "POST /api/v1/evaluation/search в каждый движок для каждого запроса, последовательно "
            "на одном стенде после загрузки индексов. Контроль качества повторяется на известной "
            "ручной выборке. Доли характеризуют эту выборку."
        ),
        "",
        (
            f"Магазин — снимок первых видимых карточек от {inputs.capture_date}, регион "
            f"{inputs.region}. Доступность карточек магазина взята из сопоставленного локального "
            f"фида с положительной ценой. Карточек без сопоставления — "
            f"{summaries['store']['overall']['unmapped_cards']}. При неизвестном идентификаторе "
            "позиции исключаем запрос из соответствующего знаменателя. Полнота магазина относится "
            "к видимым карточкам. Снимок не содержит уточнений, серверных задержек или времени "
            "загрузки страницы."
        ),
        "",
        (
            "Точность делит число принятых разных семейств среди первых четырёх "
            "карточек на четыре. Покрытие дано числом оценённых запросов из применимых. Полнота "
            "серверных движков учитывает все основные группы. Уточнения считаются совпавшими, "
            "когда движок отметил неоднозначность и множество категорий совпало с разметкой."
        ),
        "",
        f"SHA-256 выборки — `{inputs.eval_hash}`. SHA-256 снимка — `{inputs.store_hash}`.",
        "",
        "| Группа | Движок | Ответы | Эталон первым | Точность @4 | ≥4 доступных | Пусто | Уточнения |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for group, label in GROUPS.items():
        for engine in ENGINES:
            data = summaries[engine][group]
            metrics = " | ".join(format_ratio(data[m.key], m.slots) for m in METRICS)
            lines.append(
                f"| {label} | {LABELS[engine]} | {data['observed']}/{data['total']} | {metrics} |"
            )
    lines += [
        "",
        "| Движок | Весь HTTP-вызов, медиана / P95, мс | Сценарий по trace, медиана / P95, мс | Вызовы модели поиска |",
        "|---|---:|---:|---:|",
    ]
    for engine in ENGINES:
        overall = summaries[engine]["overall"]
        model_calls = overall["model_calls"]
        lines.append(
            f"| {LABELS[engine]} | {format_latency(overall['latency_ms'])} | "
            f"{format_latency(overall['scenario_latency_ms'])} | "
            f"{model_calls if model_calls is not None else '—'} |"
        )
    lines += [
        "",
        (
            "Задержки взяты из успешных запросов. HTTP измерен монотонными часами клиента, "
            "серверный сценарий — из trace ответа. P95 — ближайший ранг."
        ),
        "",
        (
            "Разница дана в процентных пунктах на запросах с оценкой в обоих движках. "
            "Для пустых ответов рост доли считается ухудшением."
        ),
        "",
        "| Базовая линия | Метрика | Разница, п.п. | Пар | Ухудшения гибридного |",
        "|---|---|---:|---:|---|",
    ]
    for engine, comparison in comparisons.items():
        for metric in METRICS:
            result = cast(Comparison, comparison[metric.key])
            delta = result["delta"]
            change = "—" if delta is None else f"{100 * delta:+.1f}"
            regressions = ", ".join(result["regressions"]) or "—"
            lines.append(
                f"| {LABELS[engine]} | {metric.label} | {change} | "
                f"{result['paired_cases']} | {regressions} |"
            )
    lines += [
        "",
        "<details>",
        "<summary>Замечания по всем запросам и движкам</summary>",
        "",
        "| Запрос | Гибридный | BM25 | Магазин |",
        "|---|---|---|---|",
    ]
    for row in evaluations:
        cells = " | ".join(per_case_issues(row, engine) for engine in ENGINES)
        lines.append(f"| {row.case.id} «{escape_cell(row.case.query)}» | {cells} |")
    lines.extend(["", "</details>"])
    return "\n".join(lines)


def publish(
    evaluations: list[Evaluation],
    inputs: Inputs,
    started: datetime,
    run: int,
    model: str,
    output: Path,
    evidence: Path,
) -> None:
    groups = {
        group: [
            row
            for row in evaluations
            if group in {"overall", row.case.stratum, row.case.reference.kind}
        ]
        for group in GROUPS
    }
    summaries = {
        engine: {key: aggregate(rows, engine) for key, rows in groups.items()} for engine in ENGINES
    }
    comparisons: dict[Engine, dict[str, dict[str, object]]] = {
        engine: compare(evaluations, engine) for engine in ENGINES if engine != "smart"
    }
    summary = {
        "schema_version": 1,
        "run": run,
        "started_at": started.isoformat(),
        "completed_at": datetime.now(UTC).isoformat(),
        "model": model,
        "eval_set_sha256": inputs.eval_hash,
        "store_sha256": inputs.store_hash,
        "store_capture_date": inputs.capture_date,
        "store_region": inputs.region,
        "engines": summaries,
        "comparisons": comparisons,
        "cases": [row.detail() for row in evaluations],
    }
    markdown = render_report(evaluations, summaries, comparisons, inputs, started, run, model)
    updated = update_evidence(
        evidence.read_text(encoding="utf-8") if evidence.exists() else "", run, markdown
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(updated, encoding="utf-8")


def update_evidence(existing: str, run: int, markdown: str) -> str:
    start = f"<!-- evaluation:run-{run}:start -->"
    end = f"<!-- evaluation:run-{run}:end -->"
    block = f"{start}\n{markdown}\n{end}"
    if start in existing or end in existing:
        pattern = f"{re.escape(start)}.*?{re.escape(end)}"
        if existing.count(start) != 1 or existing.count(end) != 1:
            raise ValueError(f"invalid evidence markers for run {run}")
        updated, count = re.subn(pattern, lambda _: block, existing, flags=re.DOTALL)
        if count != 1:
            raise ValueError(f"misordered evidence markers for run {run}")
        return updated
    footer = "\n---\n\n<sub>"
    before, found, after = existing.rpartition(footer)
    if found:
        return f"{before.rstrip()}\n\n{block}\n{footer}{after}"
    return "\n\n".join(part for part in (existing.rstrip(), block) if part) + "\n"
