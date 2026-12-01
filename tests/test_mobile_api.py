from flask import Flask

from app import Category, Offer, Product, ProductBarcode, Store, User, db
from mobile_app.api.mobile_api import register_mobile_api


def make_app():
    app = Flask(__name__)
    app.config.update(
        TESTING=True,
        SECRET_KEY="mobile-api-test-secret",
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    db.init_app(app)
    with app.app_context():
        db.create_all()
        register_mobile_api(app, db, Product, Category, Store, Offer, ProductBarcode)
    return app


def seed(app):
    with app.app_context():
        category = Category(name="Phones", active=True)
        active_store = Store(name="Active Store", active=True)
        inactive_store = Store(name="Inactive Store", active=False)
        db.session.add_all([category, active_store, inactive_store])
        db.session.flush()
        first = Product(name="Phone A", price=1000, category_id=category.id, active=True)
        second = Product(name="Phone B", price=2000, category_id=category.id, active=True)
        hidden = Product(name="Hidden", price=1, category_id=category.id, active=False)
        db.session.add_all([first, second, hidden])
        db.session.flush()
        db.session.add_all([
            Offer(product_id=first.id, store_id=active_store.id, price=700, in_stock=True),
            Offer(product_id=first.id, store_id=active_store.id, price=600, in_stock=False),
            Offer(product_id=first.id, store_id=inactive_store.id, price=100, in_stock=True),
            Offer(product_id=second.id, store_id=active_store.id, price=1500, in_stock=True),
        ])
        db.session.commit()
        return first.id, second.id, hidden.id


def test_mobile_compare_matches_web_offer_visibility_and_sorting():
    app = make_app()
    first_id, second_id, _ = seed(app)

    response = app.test_client().get(f"/api/mobile/compare?ids={first_id},{second_id}")

    assert response.status_code == 200
    data = response.get_json()
    assert data["count"] == 2
    first = data["items"][0]
    assert first["lowest_offer_price"] == 700
    assert first["highest_offer_price"] == 700
    assert first["offer_count"] == 1
    assert first["offers"][0]["store"] == "Active Store"


def test_mobile_compare_rejects_invalid_and_inactive_products():
    app = make_app()
    first_id, _, hidden_id = seed(app)
    client = app.test_client()

    assert client.get(f"/api/mobile/compare?ids={first_id}").status_code == 400
    assert client.get(f"/api/mobile/compare?ids={first_id},{first_id}").status_code == 400
    assert client.get(f"/api/mobile/compare?ids={first_id},{hidden_id}").status_code == 404


def test_mobile_product_detail_excludes_unavailable_and_inactive_store_offers():
    app = make_app()
    first_id, _, _ = seed(app)

    response = app.test_client().get(f"/api/mobile/products/{first_id}")

    assert response.status_code == 200
    offers = response.get_json()["offers"]
    assert len(offers) == 1
    assert offers[0]["price"] == 700



def test_barcode_lookup_rejects_invalid_check_digit():
    app = make_app()
    response = app.test_client().get("/api/mobile/barcode/3017620422004")
    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_barcode"


def test_barcode_lookup_returns_existing_kharidino_product():
    app = make_app()
    with app.app_context():
        product = Product(name="Nutella", price=0, active=True)
        db.session.add(product)
        db.session.flush()
        db.session.add(ProductBarcode(code="3017620422003", product_id=product.id,
                                      status="approved", source="seller",
                                      product_name="Nutella"))
        db.session.commit()
    response = app.test_client().get("/api/mobile/barcode/3017620422003")
    assert response.status_code == 200
    data = response.get_json()
    assert data["found"] is True
    assert data["source"] == "kharidino"
    assert data["product"]["name"] == "Nutella"


def test_barcode_lookup_uses_external_catalog_when_local_product_missing(monkeypatch):
    from types import SimpleNamespace
    import mobile_app.api.mobile_api as mobile_api

    app = make_app()
    def fake_get(url, headers, timeout):
        assert "3017620422003" in url
        assert headers["User-Agent"].startswith("Kharidino/")
        return SimpleNamespace(status_code=200, json=lambda: {
            "status": 1,
            "product": {
                "product_name": "Nutella",
                "brands": "Ferrero",
                "quantity": "350 g",
                "image_front_url": "https://images.example.test/nutella.jpg",
            },
        })
    monkeypatch.setattr(mobile_api.requests, "get", fake_get)
    response = app.test_client().get("/api/mobile/barcode/3017620422003")
    assert response.status_code == 200
    data = response.get_json()
    assert data["found"] is True
    assert data["name"] == "Nutella"
    assert data["brand"] == "Ferrero"
    assert data["image"].endswith("nutella.jpg")


def test_barcode_submission_requires_login_and_is_moderated():
    app = make_app()
    client = app.test_client()
    payload = {"barcode": "3017620422003", "name": "Nutella", "brand": "Ferrero"}
    assert client.post("/api/mobile/barcode/submit", json=payload).status_code == 401
    with app.app_context():
        user = User(name="Seller", email="seller@example.test", password="hashed", role="user")
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    with client.session_transaction() as browser_session:
        browser_session["user_id"] = user_id
        browser_session["csrf_token"] = "test-csrf-token"
        browser_session["_kharidino_csrf_token"] = "test-csrf-token"
    response = client.post("/api/mobile/barcode/submit", json=payload,
                           headers={"X-CSRF-Token": "test-csrf-token"})
    assert response.status_code == 201
    assert response.get_json()["status"] == "pending"



def test_barcode_submission_rejects_corrupt_image_with_valid_jpeg_signature():
    from io import BytesIO

    app = make_app()
    client = app.test_client()
    with app.app_context():
        user = User(name="Seller", email="image-seller@example.test", password="hashed", role="user")
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    with client.session_transaction() as browser_session:
        browser_session["user_id"] = user_id
        browser_session["csrf_token"] = "image-csrf-token"
        browser_session["_kharidino_csrf_token"] = "image-csrf-token"

    response = client.post(
        "/api/mobile/barcode/submit",
        data={
            "barcode": "4006381333931",
            "name": "Corrupt image sample",
            "image": (BytesIO(bytes([255, 216, 255]) + b"not-a-real-jpeg"), "sample.jpg"),
        },
        headers={"X-CSRF-Token": "image-csrf-token"},
        content_type="multipart/form-data",
    )
    assert response.status_code == 400
    assert response.get_json()["error"] == "invalid_image"


def test_external_barcode_match_is_cached_and_can_be_enriched_by_seller(monkeypatch):
    from types import SimpleNamespace
    import mobile_app.api.mobile_api as mobile_api

    app = make_app()
    calls = []
    def fake_get(url, headers, timeout):
        calls.append(url)
        return SimpleNamespace(status_code=200, json=lambda: {
            "status": 1,
            "product": {"product_name": "Imported item", "brands": "Brand X",
                        "image_front_url": "https://images.example.test/item.jpg"},
        })
    monkeypatch.setattr(mobile_api.requests, "get", fake_get)
    client = app.test_client()
    first = client.get("/api/mobile/barcode/3017620422003")
    second = client.get("/api/mobile/barcode/3017620422003")
    assert first.get_json()["found"] is True
    assert second.get_json()["name"] == "Imported item"
    assert len(calls) == 1

    with app.app_context():
        user = User(name="Seller", email="seller2@example.test", password="hashed", role="user")
        db.session.add(user)
        db.session.commit()
        user_id = user.id
    with client.session_transaction() as browser_session:
        browser_session["user_id"] = user_id
        browser_session["csrf_token"] = "test-csrf-token"
        browser_session["_kharidino_csrf_token"] = "test-csrf-token"
    response = client.post("/api/mobile/barcode/submit",
                           json={"barcode": "3017620422003", "name": "Corrected item"},
                           headers={"X-CSRF-Token": "test-csrf-token"})
    assert response.status_code == 201
    with app.app_context():
        row = ProductBarcode.query.filter_by(code="3017620422003").first()
        assert row.status == "pending"
        assert row.product_name == "Corrected item"


def test_admin_can_approve_a_barcode_submission():
    app = make_app()
    with app.app_context():
        admin = User(name="Admin", email="admin-barcode@example.test",
                     password="hashed", role="admin")
        db.session.add(admin)
        db.session.flush()
        submission = ProductBarcode(code="3017620422003", status="pending",
                                    source="seller", submitted_by=admin.id,
                                    product_name="Approved product", brand="Brand",
                                    description="Test product")
        db.session.add(submission)
        db.session.commit()
        admin_id = admin.id
        submission_id = submission.id
    client = app.test_client()
    with client.session_transaction() as browser_session:
        browser_session["user_id"] = admin_id
        browser_session["csrf_token"] = "admin-csrf-token"
        browser_session["_kharidino_csrf_token"] = "admin-csrf-token"
    response = client.post(f"/api/mobile/barcode/submissions/{submission_id}/approve",
                           headers={"X-CSRF-Token": "admin-csrf-token"})
    assert response.status_code == 201
    with app.app_context():
        row = db.session.get(ProductBarcode, submission_id)
        assert row.status == "approved"
        assert row.product is not None
        assert row.product.name == "Approved product"
