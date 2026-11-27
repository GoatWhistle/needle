import pytest

from app.domain.offer_compatibility import explicit_compatibility
from app.domain.upsell import compatibility_attributes, coverage


def test_catalog_bullet_field_preserves_full_supported_os_labels() -> None:
    description = (
        "Язык интерфейса: русская версия, мультиязычный • Срок действия: 12 мес. • "
        "Платформа: MS Windows 8 64-bit/Windows 10 64-bit/Windows 11 • Тип лицензии: подписка"
    )
    assert explicit_compatibility(description) == {
        "Операционная система": ["MS Windows 8 64-bit", "Windows 10 64-bit", "Windows 11"]
    }


def test_generic_platform_markers_do_not_grant_universal_support() -> None:
    description = "Платформа: All Platforms/Mac OSX/Multiple Platform/Unix/Windows"
    assert explicit_compatibility(description) == {
        "Операционная система": ["Mac OSX", "Unix", "Windows"]
    }


def test_exact_dimensions_match_existing_offer_coverage() -> None:
    description = (
        "Поддерживаемые ОС: Linux<br/>Версия ОС: 6.1; "
        "Совместимая архитектура/платформа: x86-64, X86-64 • Версия платформы: 2.0"
    )
    got = explicit_compatibility(description)
    required = compatibility_attributes(
        {
            "ОС": ["Linux"],
            "Платформа": ["x86-64"],
            "Версия ОС": ["6.1"],
            "Версия платформы": ["2.0"],
        }
    )
    assert coverage(required, got) == {
        "os": ["Linux"],
        "platform": ["x86-64"],
        "version": ["ОС 6.1", "Платформа 2.0"],
    }


@pytest.mark.parametrize(
    "description",
    [
        "Версии для Windows и Linux.",
        "Концентратор совместим с Windows 7, 8, 8.1, 10 и 11.",
        "Не поддерживаемые ОС: Windows",
        "Платформа: Windows/Linux не поддерживается",
        "Платформа: Windows • Windows больше не поддерживается.",
        "Платформа: Windows, кроме Windows 11",
        "Требования к серверу другой редакции: • Платформа: Linux",
        "Требования к серверу другой редакции.\nПлатформа: Linux",
        "Платформа: Windows. Сравните Linux",
        "Платформа: Windows 10/11",
        "Платформа: Windows/Linux • Версия ОС: 11",
        "Версия продукта: 10",
        "Платформа: ESD",
        "Платформа: другое или отсутствует",
    ],
)
def test_absent_ambiguous_or_negative_evidence_is_ignored(description: str) -> None:
    assert explicit_compatibility(description) == {}
