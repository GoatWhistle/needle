from app.domain.catalog_identity import HardwarePosition, group_hardware


def test_hardware_identity_preserves_model_numbers_and_catalog_scope() -> None:
    first = HardwarePosition(31, "vendor", 9, "Server RS108 2x32GB")
    second = HardwarePosition(50, "vendor", 9, "SERVER RS108 2x32GB")
    different_model = HardwarePosition(33, "vendor", 9, "Server RS110 2x32GB")
    different_vendor = HardwarePosition(34, "another", 9, first.name)
    different_category = HardwarePosition(35, "vendor", 10, first.name)
    assert group_hardware(
        [second, different_model, different_vendor, different_category, first]
    ) == {31: -31, 50: -31, 33: -33, 34: -34, 35: -35}
