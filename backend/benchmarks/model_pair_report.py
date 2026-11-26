from collections import Counter
from collections.abc import Sequence

from metrics import METRICS
from model_pair import Run, Sample, Task
from report_tables import escape_cell

from app.domain.evaluation import latency

NAMES = {"intent_refinement": "Уточнение намерения", "candidate_judge": "Проверка кандидатов"}
REASONS = {
    "accepted": "ответ подтверждён",
    "ungrounded": "ответ без подтверждения",
    "timeout": "таймаут",
    "cache_miss": "промах кэша",
    "provider_failure": "ошибка провайдера или проверки ответа",
}


def tokens(values: list[int | None]) -> str:
    known = [v for v in values if v is not None]
    return f"{sum(known) if known else 'н/д'} ({len(known)}/{len(values)})"


def task_table(steps: list[Task]) -> list[str]:
    lines = [
        "## Языковые задачи прогона 4",
        "",
        (
            "Токены суммируются по внешним попыткам с известным расходом. В скобках указан охват. "
            "Время задачи включает чтение кэша и проверку результата. Таймауты входят в задержку."
        ),
        "",
        (
            "| Задача | Шагов | Внешних вызовов | Подтверждено | Без подтверждения | "
            "Из кэша | Возврат к правилам | Таймауты | Токены входа | Токены выхода | "
            "Медиана / p95, мс (n) |"
        ),
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in sorted({s.name for s in steps}):
        subset = [s for s in steps if s.name == name]
        external = [s for s in subset if s.calls]
        timing = latency(s.elapsed_ms for s in subset)
        duration = (
            f"{timing.median:.0f} / {timing.p95:.0f} ({timing.sample_size})"
            if timing.median is not None and timing.p95 is not None
            else "н/д (0)"
        )
        reasons = Counter(s.reason for s in subset)
        lines.append(
            f"| {NAMES.get(name, name)} | {len(subset)} | {sum(s.calls for s in subset)} | "
            f"{reasons['accepted']} | {reasons['ungrounded']} | {sum(s.cached for s in subset)} | "
            f"{sum(s.source == 'rules' for s in subset)} | {reasons['timeout']} | "
            f"{tokens([s.input_tokens for s in external])} | "
            f"{tokens([s.output_tokens for s in external])} | {duration} |"
        )
    return lines


def change(before: int | None, after: int | None) -> str:
    if before is None and after is None:
        return "·"
    left = str(int(before)) if before is not None else "н/д"
    right = str(int(after)) if after is not None else "н/д"
    if before == after:
        return left
    return f"{left} → {right}"


def decision(s: Task) -> str:
    origin = "кэш, " if s.cached else ""
    return f"{NAMES.get(s.name, s.name)} — {origin}{REASONS.get(s.reason, s.reason)}"


def case_row(a: Sample, b: Sample) -> str:
    signs = set()
    values = []
    for metric in METRICS:
        old, new = metric.read(a.score), metric.read(b.score)
        values.append(change(old, new))
        if old is not None and new is not None and old != new:
            signs.add("рост" if (new - old) * metric.direction > 0 else "снижение")
    quality = " и ".join(sorted(signs)) or "без изменений"
    if a.status != "ok" or b.status != "ok":
        quality = f"{a.status} → {b.status}"
    steps = ", ".join(decision(s) for s in b.steps)
    if not steps:
        steps = "правила" if b.status == "ok" else "нет трассы"
    return (
        f"| {a.case.id} | {escape_cell(a.case.query)} | {' | '.join(values)} | {quality} | "
        f"{b.calls if b.calls is not None else 'н/д'} | {steps} |"
    )


def quality_table(pairs: Sequence[tuple[Sample, Sample]]) -> list[str]:
    lines = [
        "| Показатель | Прогон 3 | Прогон 4 | Разница, п. п. |",
        "|---|---:|---:|---:|",
    ]
    for m in METRICS:
        measures = [(m.read(a.score), m.read(b.score)) for a, b in pairs]
        known = [(old, new) for old, new in measures if old is not None and new is not None]
        before = sum(old for old, _ in known)
        after = sum(new for _, new in known)
        denominator = len(known) * m.slots
        delta = f"{100 * (after - before) / denominator:+.2f}" if denominator else "н/д"
        lines.append(f"| {m.label} | {before}/{denominator} | {after}/{denominator} | {delta} |")
    return lines


def render(before: Run, after: Run) -> str:
    pairs = list(zip(before.samples, after.samples, strict=True))
    ok = [b for b in after.samples if b.status == "ok"]
    modes = ", ".join(
        f"{mode} × {n}" for mode, n in sorted(Counter(b.mode or "?" for b in ok).items())
    )
    steps = [s for b in ok for s in b.steps]
    fallback = sum(s.source == "rules" for s in steps)
    rate = f"{fallback}/{len(steps)} ({fallback / len(steps):.1%})" if steps else "0/0"
    lines = [
        "# Правила и языковая модель в поиске",
        "",
        (
            f"Размер замороженной выборки — {len(pairs)}. Прогон 3 начался "
            f"{before.started.isoformat(timespec='seconds')}, прогон 4 — "
            f"{after.started.isoformat(timespec='seconds')}. Считаем парную разницу на запросах, "
            "где показатель известен в обоих ответах."
        ),
        "",
        *quality_table(pairs),
        "",
        (
            f"Ответы поиска с измерениями в прогоне 4 — {len(ok)}/{len(pairs)}. Режимы в трассировке — "
            f"{modes or 'нет данных'}. Внешних вызовов — {sum(s.calls for s in steps)}. "
            f"Без языковых задач прошло {sum(not b.steps for b in ok)}/{len(ok)} успешных запросов. "
            f"Возврат к правилам среди запущенных задач — {rate}."
        ),
        "",
        *task_table(steps),
        "",
        "## Сравнение по запросам",
        "",
        (
            "Одинаковое значение показано один раз. Стрелка ведёт от правил к результату прогона 4. "
            "Точка означает, что показатель неприменим или измерение отсутствует. В колонке «Пусто» "
            "единица означает пустую выдачу. Для точности показано число допустимых семейств на четыре места."
        ),
        "",
        (
            "| ID | Запрос | Эталон первым | Допустимых @4 | ≥4 доступны | Пусто | Уточнения | "
            "Качество | Вызовы в прогоне 4 | Задачи в прогоне 4 |"
        ),
        "|---|---|---:|---:|---:|---:|---:|---|---:|---|",
        *(case_row(a, b) for a, b in pairs),
    ]
    return "\n".join(lines) + "\n"
