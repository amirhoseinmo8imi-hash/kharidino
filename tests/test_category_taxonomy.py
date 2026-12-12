from category_taxonomy import CATEGORY_PROFILES, get_category_profile


def test_all_major_marketplace_departments_have_distinct_profiles():
    expected = {
        "digital", "home_kitchen", "fashion", "supermarket", "beauty_health",
        "toys_games", "books_stationery", "sports_travel", "automotive_tools",
        "local_products", "jewelry", "pets", "office",
    }
    assert expected.issubset(CATEGORY_PROFILES.keys())
    assert len(CATEGORY_PROFILES) >= 13


def test_kitchen_profile_has_product_specific_facets_not_generic_filters():
    profile = get_category_profile("خانه و آشپزخانه")
    keys = {facet["key"] for facet in profile["facets"]}
    assert profile["key"] == "home_kitchen"
    assert {"material", "capacity", "power", "dimensions"}.issubset(keys)


def test_games_profile_supports_platform_genre_and_age_filters():
    profile = get_category_profile("بازی و سرگرمی")
    keys = {facet["key"] for facet in profile["facets"]}
    assert profile["key"] == "toys_games"
    assert {"platform", "genre", "age", "players"}.issubset(keys)


def test_fashion_profile_includes_size_color_fit_and_season():
    profile = get_category_profile("مد و پوشاک")
    keys = {facet["key"] for facet in profile["facets"]}
    assert {"size", "color", "fit", "season"}.issubset(keys)


def test_profile_options_are_unique_and_safe_for_form_values():
    for profile in CATEGORY_PROFILES.values():
        assert profile["title"]
        assert profile["tools"]
        for facet in profile["facets"]:
            assert facet["key"].replace("_", "").isalnum()
            assert len(facet["options"]) == len(set(facet["options"]))
            assert all(isinstance(value, str) and value for value in facet["options"])


def test_unknown_category_uses_safe_general_profile():
    profile = get_category_profile("دسته نامشخص")
    assert profile["key"] in CATEGORY_PROFILES
    assert profile["facets"]
