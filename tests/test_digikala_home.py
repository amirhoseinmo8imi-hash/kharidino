from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_digikala_inspired_home_uses_real_kharidino_routes():
    page = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
    assert 'class="kh-dk-home"' in page
    assert 'data-voice-search' in page
    for route in ("compare", "stores", "vehicles", "cinema", "seller_register"):
        assert "url_for('" + route + "')" in page
    assert 'url_for(\'category\', category_id=category.id)' in page


def test_new_home_styles_are_mobile_and_dark_mode_aware():
    css = (ROOT / "static" / "css" / "kharidino-digikala-inspired-home.css").read_text(encoding="utf-8")
    assert "@media(max-width:720px)" in css
    assert ".kh-modern-dark .kh-dk-promo" not in css  # the promo uses its own dark palette
    assert ".kh-modern-dark .kh-dk-search" in css
    assert ".kh-dk-service-rail" in css


def test_voice_search_is_progressive_and_loaded():
    js = (ROOT / "static" / "js" / "kharidino-home-voice-search.js").read_text(encoding="utf-8")
    base = (ROOT / "templates" / "base.html").read_text(encoding="utf-8")
    assert "SpeechRecognition" in js
    assert "fa-IR" in js
    assert "kharidino-home-voice-search.js" in base
