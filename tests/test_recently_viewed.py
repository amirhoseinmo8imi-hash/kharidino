from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_recently_viewed_api_is_bounded_and_excludes_inactive_products():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert '@app.get("/api/catalog/recently-viewed")' in app
    assert 'raw_ids[:8]' in app
    assert 'Product.active.is_(True)' in app
    assert '"price": int(lowest_price(product) or 0)' in app
    assert '"url": url_for("product_detail", product_id=product.id)' in app


def test_recently_viewed_is_local_first_and_loaded_globally():
    js = (ROOT / "static" / "js" / "kharidino-recently-viewed.js").read_text(encoding="utf-8")
    base = (ROOT / "templates" / "base.html").read_text(encoding="utf-8")
    css = (ROOT / "static" / "css" / "kharidino-digikala-inspired-home.css").read_text(encoding="utf-8")
    assert "kharidino.recentlyViewed.v1" in js
    assert "localStorage.setItem" in js
    assert "/api/catalog/recently-viewed?ids=" in js
    assert "textContent" in js
    assert "kharidino-recently-viewed.js" in base
    assert ".kh-recent-grid" in css
    assert "@media(max-width:720px)" in css
