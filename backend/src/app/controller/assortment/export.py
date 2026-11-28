import csv
from io import StringIO

from app.usecase.assortment_record import GapDecision

HEADERS = (
    "Группа",
    "Примеры запросов",
    "Период",
    "Уникальные сессии",
    "Поиски",
    "Основание",
    "Решено",
)


def spreadsheet_text(value: str) -> str:
    if value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n")):
        return "'" + value
    return value


def gaps_csv(decisions: list[GapDecision]) -> str:
    output = StringIO(newline="")
    output.write("\ufeff")
    writer = csv.writer(output)
    writer.writerow(HEADERS)
    for decision in decisions:
        writer.writerow(
            (
                spreadsheet_text(decision.group_key),
                spreadsheet_text("\n".join(decision.queries)),
                f"{decision.first_search_at.isoformat()} / {decision.last_search_at.isoformat()}",
                decision.sessions,
                decision.searches,
                spreadsheet_text(decision.basis),
                decision.decided_at.isoformat(),
            )
        )
    return output.getvalue()
