import re
from urllib.parse import urlsplit


def json_object(value: object, fields: set[str], label: str) -> dict[str, object]:
    if not isinstance(value, dict) or value.keys() != fields:
        raise ValueError(f"Malformed {label}: expected fields {', '.join(sorted(fields))}")
    return value


def json_array(value: object, label: str, *, allow_empty: bool = False) -> list[object]:
    if not isinstance(value, list) or (not value and not allow_empty):
        raise ValueError(f"Invalid {label}: expected an array")
    return value


def nonempty_text(value: object, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Invalid {label}: expected nonempty text")
    return value


def identifier(value: object, label: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", value):
        raise ValueError(f"Invalid {label}: {value!r}")
    return value


def https_source(value: object, label: str) -> str:
    source = nonempty_text(value, f"{label} source URL")
    parts = urlsplit(source)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username is not None
        or any(char.isspace() for char in source)
    ):
        raise ValueError(f"Invalid source URL in {label}: {source!r}")
    return source
