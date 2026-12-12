from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_standalone_settings_route_and_page_exist():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    page = (ROOT / "templates" / "settings_centre.html").read_text(encoding="utf-8")
    assert '@app.get("/settings")' in app
    assert 'render_template(\n        "settings_centre.html"' in app
    for section in ("appearance", "account", "notifications", "privacy", "storage", "help"):
        assert f'id="{section}"' in page


def test_settings_page_wires_existing_local_preferences_and_notification_api():
    page = (ROOT / "templates" / "settings_centre.html").read_text(encoding="utf-8")
    assert "data-pref-theme" in page
    assert "data-pref-language" in page
    assert "data-pref-size" in page
    assert "data-pref-compact" in page
    assert "data-pref-motion" in page
    assert "data-notification-pref" in page
    assert "data-notification-save" in page
    assert "data-storage-clear" in page


def test_mobile_navigation_matches_four_tab_app_structure():
    base = (ROOT / "templates" / "base.html").read_text(encoding="utf-8")
    css = (ROOT / "static" / "css" / "kharidino-settings-centre.css").read_text(encoding="utf-8")
    assert "ترب من" in base
    assert "پیشنهاد ویژه" in base
    assert "دسته‌بندی" in base
    assert "جستجو" in base
    assert "grid-template-columns:repeat(4,minmax(0,1fr))" in css
