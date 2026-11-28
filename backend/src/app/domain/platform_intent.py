import re

from app.domain.normalization import normalize
from app.domain.upsell import compatibility_attributes

_LINUX = re.compile(r"^(?:linux|astra linux|altlinux|ubuntu|debian|centos|red hat.*|suse.*)$")
_PREPOSITION = re.compile(r"\s+(?:под|для|on|for)\s+", re.IGNORECASE)


def split_linux_condition(query: str) -> tuple[str, str, bool] | None:
    parts = _PREPOSITION.split(query.strip())
    if len(parts) > 1 and parts[-2]:
        platform = normalize(parts[-1])
        if _LINUX.fullmatch(platform) and len(parts) == 2:
            return parts[0], platform, True
    subject, _, suffix = query.strip().rpartition(" ")
    if subject and normalize(suffix) == "linux":
        return subject, "linux", False
    return None


def linux_platform_evidence(
    platform: str, attributes: dict[str, list[str]]
) -> tuple[str | None, bool]:
    supported = compatibility_attributes(attributes).get("os", {})
    for value in supported.values():
        normalized = normalize(value)
        if platform == "linux":
            matches = "linux" in normalized.split() or bool(_LINUX.fullmatch(normalized))
        else:
            matches = normalized == platform or normalized.startswith(f"{platform} ")
        if matches:
            return value, True
    return None, bool(supported)
