from category_taxonomy import CATEGORY_PROFILES, SUBCATEGORIES, get_category_profile


def test_every_department_has_a_deep_subcategory_tree():
    assert set(CATEGORY_PROFILES).issubset(SUBCATEGORIES)
    for key in CATEGORY_PROFILES:
        children = SUBCATEGORIES[key]
        assert len(children) >= 1
        assert len(children) == len(set(children))
        assert all(isinstance(item, str) and item.strip() for item in children)


def test_subcategory_is_a_validated_facet_in_each_profile():
    for key, profile in CATEGORY_PROFILES.items():
        resolved = get_category_profile(profile["title"])
        subcategory = next(item for item in resolved["facets"] if item["key"] == "subcategory")
        assert subcategory["options"] == SUBCATEGORIES[resolved["key"]]


def test_department_specific_facets_are_not_replaced_by_subcategory():
    assert {"memory", "ram", "connectivity"}.issubset({f["key"] for f in get_category_profile("کالای دیجیتال")["facets"]})
    assert {"material", "capacity", "power"}.issubset({f["key"] for f in get_category_profile("خانه و آشپزخانه")["facets"]})
    assert {"size", "color", "fit"}.issubset({f["key"] for f in get_category_profile("مد و پوشاک")["facets"]})
    assert {"platform", "genre", "age"}.issubset({f["key"] for f in get_category_profile("بازی و سرگرمی")["facets"]})


def test_unknown_department_falls_back_to_general():
    assert get_category_profile("نام ناشناخته")["key"] == "general"
