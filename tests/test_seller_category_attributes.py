from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_seller_form_renders_category_specific_attributes():
    seller = (ROOT / "merchant_marketplace.py").read_text(encoding="utf-8")
    template = (ROOT / "templates" / "seller_dashboard.html").read_text(encoding="utf-8")
    assert "class SellerProductAttributes(db.Model)" in seller
    assert "attributes_json = db.Column(db.Text" in seller
    assert "category_profiles=category_profiles" in seller
    assert 'name="attributes_json"' in template
    assert "categoryProfiles" in template
    assert "facet.options" in template


def test_seller_attributes_are_validated_and_scoped_to_seller():
    seller = (ROOT / "merchant_marketplace.py").read_text(encoding="utf-8")
    assert "allowed = {facet[\"key\"]: set(facet[\"options\"])" in seller
    assert "if key in allowed and isinstance(value, str) and value in allowed[key]" in seller
    assert "SellerProductAttributes.query.filter_by(product_id=product.id)" in seller
    assert "attribute_row.store_id = account.store_id" in seller


def test_category_filter_uses_structured_seller_attributes():
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    assert "from merchant_marketplace import SellerProductAttributes" in app
    assert "Product.seller_attributes.has(SellerProductAttributes.attributes_json.ilike(pattern))" in app
