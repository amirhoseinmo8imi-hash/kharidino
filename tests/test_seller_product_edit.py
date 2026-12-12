from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_seller_catalog_exposes_edit_action_and_prefills_existing_product():
    template = (ROOT / "templates" / "seller_dashboard.html").read_text(encoding="utf-8")
    assert 'class="seller-edit-product"' in template
    assert "'id':p.id" in template
    assert "product.attributes_json" in template
    assert "seller-cancel-edit" in template
    assert 'name="id" value=""' in template


def test_seller_edit_endpoint_uses_existing_owned_product_guard():
    source = (ROOT / "merchant_marketplace.py").read_text(encoding="utf-8")
    start = source.index('def seller_product_save():')
    end = source.index('\n\n@app.post("/seller/product/delete/', start)
    handler = source[start:end]
    assert 'if pid:' in handler
    assert '_owned_product(account.store_id, pid_value)' in handler
    assert 'product.name, product.description, product.price = name, description, price' in handler
    assert 'SellerProductAttributes.query.filter_by(product_id=product.id)' in handler
    assert 'SellerProductAttributes(product_id=product.id, store_id=account.store_id)' in handler


def test_category_attribute_editor_can_be_changed_repeatedly():
    template = (ROOT / "templates" / "seller_dashboard.html").read_text(encoding="utf-8")
    assert "fields.addEventListener('change', syncAttributes)" in template
    assert "{ once: true }" not in template
