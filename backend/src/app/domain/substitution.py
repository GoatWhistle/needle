import re

from app.domain.catalog_identity import catalog_key
from app.domain.search import SearchFamily

_ADDON = re.compile(r"\b(?:plug ?ins?|plugins?|add ons?|плагин\w*|дополнени\w*|модул\w*)\b")
_PHOTO_EDITING = re.compile(
    r"\b(?:photoshop|photodirector|фотомастер|фотомонтаж|фоторедактор\w*|photo editor|"
    r"(?:редактир\w*|обработ\w*|редактор) (?:цифров\w* )?(?:фото\w*|изображени\w*))\b"
)


def same_photo_editing_task(source: SearchFamily, target: SearchFamily) -> bool:
    if source.category_id != target.category_id or "фото" not in target.category.casefold():
        return False
    source_text = catalog_key(" ".join((source.name, source.description, *source.attributes)))
    target_text = catalog_key(" ".join((target.name, target.description, *target.attributes)))
    return bool(_PHOTO_EDITING.search(source_text) and _PHOTO_EDITING.search(target_text))


def addon_mismatch(source: SearchFamily, target: SearchFamily) -> bool:
    return bool(_ADDON.search(catalog_key(source.name))) != bool(
        _ADDON.search(catalog_key(target.name))
    )
