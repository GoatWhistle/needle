from app.domain.category_scope import ScopeMatch
from app.domain.normalization import normalize


def offer_serves_scope(match: ScopeMatch, title: str, roles: set[str]) -> bool:
    words = set(normalize(title).split())
    if words & {"дистрибутив", "медиапакет", "расширение"} or "media pack" in title.casefold():
        return False
    if match.id == "vpn" and words & {"генератор", "генерация", "сертификат"}:
        return False
    if match.id == "mail" and "оператор" in words and "saas" in words:
        return False
    if match.role is None or len(roles) < 2:
        return True
    markers = {
        "desktop": {"рабочий", "desktop", "рабочая"},
        "education": {"образование", "education"},
        "client": {"клиент", "клиентский", "client"},
        "server": {"сервер", "серверный", "server"},
        "gateway": {"шлюз", "gateway"},
        "hosted": {"облако", "облачный", "hosted"},
    }
    return bool(words & markers.get(match.role, set()))
