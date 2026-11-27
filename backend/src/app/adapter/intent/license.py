from app.adapter.task_facts import INTEGER, STRING, array, fields, grounded, request
from app.domain.inference import JsonSchema, StructuredRequest
from app.domain.license_constraints import LicenseConstraints, parse_constraints


def license_request(query: str) -> StructuredRequest:
    schema = fields(
        purchase=array(
            fields(
                mode={
                    "type": "string",
                    "enum": ["new", "renewal", "migration", "upgrade", "addon", "support"],
                },
                source=STRING,
            )
        ),
        capacity=array(
            fields(
                minimum=INTEGER,
                unit={"type": "string", "enum": ["device", "user"]},
                source=STRING,
            )
        ),
    )
    structured, _ = request(
        "Extract only explicit purchase modes and minimum device or user counts. Return exact "
        "verbatim substrings from the input as sources. Leave fields empty without evidence. "
        "Version numbers, durations and price are not quantities. A default is not explicit. "
        "Use the token device for computers, PCs and devices (ПК, компьютеры, устройства), "
        "and user for users (пользователи). Return only JSON, using this exact structure. "
        'Example input: Editor продление на 4 ПК. Output: {"purchase":[{"mode":"renewal",'
        '"source":"продление"}],"capacity":[{"minimum":4,"unit":"device","source":"на 4 ПК"}]}.',
        schema,
        {"query": query},
        lambda value: value,
    )
    return structured


def decode_license_constraints(query: str, answer: JsonSchema) -> LicenseConstraints:
    _, validate = request(
        "",
        license_request(query).schema,
        {},
        lambda value: value,
    )
    output = validate(answer)
    parsed = parse_constraints(query)
    purchases = {(rule.mode, rule.source): rule for rule in parsed.purchase}
    capacities = {(rule.minimum, rule.unit): rule for rule in parsed.capacity}
    try:
        purchase = tuple(
            dict.fromkeys(purchases[item["mode"], item["source"]] for item in output["purchase"])
        )
        capacity_items = []
        for item in output["capacity"]:
            rule = capacities[item["minimum"], item["unit"]]
            source = item["source"]
            if not grounded(source, (rule.source,)) or not grounded(source, (query,)):
                raise ValueError("Ungrounded capacity")
            evidence = parse_constraints(source).capacity
            if not any((c.minimum, c.unit) == (rule.minimum, rule.unit) for c in evidence):
                raise ValueError("Incomplete capacity evidence")
            capacity_items.append(rule)
        capacity = tuple(dict.fromkeys(capacity_items))
    except KeyError as exc:
        raise ValueError("Ungrounded licence condition") from exc
    return LicenseConstraints(purchase, capacity)
