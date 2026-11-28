import re
from functools import lru_cache

from app.domain.catalog_identity import catalog_key
from app.domain.normalization import normalize
from app.domain.search import ProductTask, SearchFamily

_PRODUCT_RULES: dict[ProductTask, re.Pattern[str]] = {
    "cad": re.compile(
        r"^(?:autodesk )?(?:autocad|bricscad|zwcad)\b|"
        r"^(?:платформа nanocad|nanocad (?:комплект|platform)|nanocad$|компас (?:3d|график))\b"
    ),
    "office": re.compile(
        r"^(?:microsoft (?:office|365)|libreoffice|onlyoffice|р7 офис|мойофис|мо[йи] офис|"
        r"officesuite|mobioffice|яндекс 360)\b"
    ),
    "remote": re.compile(r"\b(?:anydesk|ассистент|rudesktop|teamviewer)\b"),
    "meetings": re.compile(r"\b(?:мтс линк|trueconf|контур толк|zoom)\b"),
    "photos": re.compile(
        r"\b(?:photoshop|paintshop|photodirector|фотомастер|фотомонтаж|"
        r"фоторедактор\w*|photo editor|coreldraw graphics suite)\b"
    ),
    "network_scan": re.compile(
        r"\b(?:сканер вс|ревизор сети|xspider|vulnerability scanner|сканер уязвимостей)\b"
    ),
    "backup": re.compile(
        r"\b(?:кибер бэкап (?:стандартная|расширенная)|хайстекс акура резервное копирование|backup exec|"
        r"veeam backup|acronis cyber backup)\b"
    ),
    "signature": re.compile(r"\b(?:криптоарм|crypt[oа]rm)\b"),
    "endpoint": re.compile(
        r"\b(?:endpoint (?:security|protection)|desktop security|"
        r"small office security|total security для бизнеса)\b"
    ),
}
_ADDONS = re.compile(
    r"\b(?:plug ?ins?|plugins?|add ons?|плагин\w*|дополнени\w*|модул\w*|modplus)\b"
)
_TASK_QUERIES: dict[ProductTask, re.Pattern[str]] = {
    "remote": re.compile(r"^(?:удаленн\w* доступ|дистанционн\w* управлени\w*|remote desktop)\b"),
    "meetings": re.compile(
        r"^(?:видеоконференц\w*|видеовстреч\w*|(?:программа )?онлайн встреч\w*|"
        r"video (?:meeting|conference)\w*)\b"
    ),
    "network_scan": re.compile(r"^(?:сканер уязвимост\w*|vulnerability scanner)\b"),
    "signature": re.compile(r"^(?:электронн\w* (?:цифров\w* )?подпис\w*|electronic signature)\b"),
    "backup": re.compile(r"^(?:резервн\w* копировани\w* сервер\w*|server backup)\b"),
    "endpoint": re.compile(r"^(?:защита рабоч\w* станци\w*|антивирус (?:office|офис\w*))\b"),
}
_REPLACEMENT = frozenset(
    {
        "замена",
        "заменить",
        "аналог",
        "альтернатива",
        "вместо",
        "импортозамещение",
        "российский",
        "отечественный",
    }
)


def replacement_subject(text: str) -> str | None:
    words = text.split()
    if not _REPLACEMENT.intersection(words):
        return None
    return " ".join(word for word in words if word not in _REPLACEMENT | {"чем", "что"})


def query_task(text: str) -> ProductTask | None:
    text = catalog_key(text)
    return next((task for task, rule in _TASK_QUERIES.items() if rule.search(text)), None)


@lru_cache(maxsize=20000)
def _product_task(name: str, product_type: str) -> ProductTask | None:
    name = catalog_key(name)
    if product_type != "software" or _ADDONS.search(name):
        return None
    return next((task for task, rule in _PRODUCT_RULES.items() if rule.search(name)), None)


def named_line_task(word: str) -> ProductTask | None:
    return _product_task(word, "software")


def product_task(family: SearchFamily) -> ProductTask | None:
    return _product_task(family.name, family.product_type)


def named_task_source(text: str, families: list[SearchFamily]) -> SearchFamily | None:
    candidates = []
    for f in families:
        if product_task(f) is None:
            continue
        words = normalize(f.name).split()
        vendor_words = set(normalize(f.vendor_name).split()) | set(normalize(f.vendor).split())
        without_vendor = " ".join(word for word in words if word not in vendor_words)
        title = " ".join(words)
        if text in {title, without_vendor}:
            candidates.append((text != title, len(words), not f.available_count, f.id, f))
    best = min(candidates, key=lambda item: item[:4], default=None)
    return best[4] if best else None


def task_fit(task: ProductTask, family: SearchFamily, query: str) -> int:
    name = catalog_key(family.name)
    if task == "cad":
        return -int(bool(re.search(r"\b(?:home|домашн\w*)\b", name)))
    if task == "network_scan":
        return int("сканер вс" in name or "vulnerability scanner" in name)
    if task == "signature":
        return -int("vipnet" in name)
    if task == "endpoint" and query.startswith("антивирус"):
        return int("small office security" in name)
    if task == "endpoint" and query.startswith("защита"):
        return int("endpoint" in name)
    return 0
