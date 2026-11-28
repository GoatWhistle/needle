from app.domain.assembly import assemble
from app.domain.intent import infer
from app.domain.search import SearchCatalog, SearchCategory, SearchFamily


def family(
    fid: int, name: str, vendor: str, category: int = 10, available: int = 1
) -> SearchFamily:
    return SearchFamily(
        id=fid,
        name=name,
        vendor=vendor,
        vendor_name=vendor,
        category_id=category,
        category={10: "Антивирусы", 20: "Программы для виртуализации"}.get(
            category, "Российская виртуализация"
        ),
        product_type="software",
        description="",
        variant_count=available or 1,
        available_count=available,
        popularity=0.0,
        margin=0.0,
    )


def catalog(*items: SearchFamily) -> SearchCatalog:
    categories = {
        f.category_id: SearchCategory(id=f.category_id, name=f.category, parent_id=None)
        for f in items
    }
    return SearchCatalog({f.id: f for f in items}, categories, {})


def test_split_brand_name_names_the_vendor_not_one_family() -> None:
    data = catalog(
        family(1, "Dr.Web CureNet!", "drweb"),
        family(2, "Dr.Web Desktop Security Suite", "drweb", available=40),
        family(3, "Dr.Web Server Security Suite", "drweb"),
    )
    intent = infer("dr.web", data)
    assert intent.family_id is None
    assert intent.vendor == "drweb"
    assert infer("dr.web curenet", data).family_id == 1


def test_brand_query_keeps_every_family_of_the_named_vendor() -> None:
    data = catalog(
        family(1, "Dr.Web CureNet!", "drweb"),
        family(2, "Dr.Web Desktop Security Suite", "drweb", available=40),
        family(3, "Dr.Web Server Security Suite", "drweb"),
        family(4, "Dr.Web Mail Security Suite", "drweb"),
        family(5, "Kaspersky Endpoint Security", "kaspersky"),
    )
    planned = assemble(infer("dr.web", data), [], data)
    shown = [r.id for r in planned.groups[0].families]
    assert set(shown) == {1, 2, 3, 4}
    assert shown[0] == 2


def test_unavailable_named_line_offers_analogs_from_related_categories() -> None:
    data = catalog(
        family(1, "VMware vSphere 7", "vmware", category=20, available=0),
        family(2, "VMware Workstation 16 Pro", "vmware", category=20, available=0),
        family(3, "ROSA Virtualization", "rosa", category=30, available=5),
        family(4, "Kaspersky Endpoint Security", "kaspersky", category=10, available=5),
    )
    planned = assemble(infer("vmware", data), [], data)
    shown = [r.id for r in planned.groups[0].families]
    assert shown == [3]
