import re

from app.domain.catalog_identity import catalog_key
from app.domain.normalization import normalize
from app.domain.product_tasks import product_task
from app.domain.search import SearchFamily

_ADDON = re.compile(r"\b(?:plug ?ins?|plugins?|add ons?|плагин\w*|дополнени\w*|модул\w*)\b")
_PHOTO_EDITING = re.compile(
    r"\b(?:photoshop|paintshop|photodirector|фотомастер|фотомонтаж|фоторедактор\w*|photo editor|"
    r"(?:редактир\w*|обработ\w*|редактор) (?:цифров\w* )?(?:фото\w*|изображени\w*))\b"
)


_OFFICE_SUITE = re.compile(r"^(?:microsoft (?:office(?: |$)|365(?: |$))|libreoffice|onlyoffice)")
_NETWORK_SCAN = re.compile(
    r"\b(?:сканер вс|ревизор сети|xspider|vulnerability scanner|сканер уязвимостей)\b"
)
SCAN_WORDS = ("сканер", "ревизор", "xspider", "scanner")


_ENDPOINT = re.compile(r"\b(?:endpoint (?:security|protection)|desktop security)\b")


def image_editing_category(name: str) -> bool:
    return "фото" in name.casefold() or "графические редакторы" in name.casefold()


def same_photo_editing_task(source: SearchFamily, target: SearchFamily) -> bool:
    if not image_editing_category(source.category) or not image_editing_category(target.category):
        return False
    source_text = catalog_key(" ".join((source.name, source.description, *source.attributes)))
    target_text = catalog_key(" ".join((target.name, target.description, *target.attributes)))
    return bool(_PHOTO_EDITING.search(source_text) and _PHOTO_EDITING.search(target_text))


def addon_mismatch(source: SearchFamily, target: SearchFamily) -> bool:
    return bool(_ADDON.search(catalog_key(source.name))) != bool(
        _ADDON.search(catalog_key(target.name))
    )


def network_scanner(name: str) -> bool:
    return bool(_NETWORK_SCAN.search(catalog_key(name)))


def same_task(source: SearchFamily, target: SearchFamily) -> bool:
    task = product_task(source)
    if task and task == product_task(target):
        return True
    if network_scanner(source.name) and network_scanner(target.name):
        return True
    if same_photo_editing_task(source, target):
        return True
    if source.category_id != target.category_id or source.product_type != target.product_type:
        return False
    source_name, target_name = catalog_key(source.name), catalog_key(target.name)
    return any(
        rule.search(source_name) and rule.search(target_name)
        for rule in (
            _OFFICE_SUITE,
            _ENDPOINT,
        )
    )


def same_product_line(
    source: SearchFamily,
    target: SearchFamily,
    source_name: tuple[str, ...],
    target_name: tuple[str, ...],
) -> bool:
    if source.vendor != target.vendor or source.category_id != target.category_id:
        return False
    if len(source_name) < 2 or source_name[:2] != target_name[:2]:
        return False
    brand = set(normalize(source.vendor_name + " " + source.vendor).split())
    prefix = set(source_name[:2]) - brand - {"программа", "комплекс", "лицензия"}
    if prefix:
        return True
    editions = {"стандарт", "стандартный", "standard", "про", "pro", "optimum", "плюс", "plus"}
    return all(
        all(word in editions or word.isdigit() for word in name[2:])
        for name in (source_name, target_name)
    )
