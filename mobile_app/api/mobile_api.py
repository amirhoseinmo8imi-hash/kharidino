import json
import re
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import requests
from flask import Blueprint, jsonify, request, session, render_template, abort


def register_mobile_api(app, db, Product, Category, Store, Offer, ProductBarcode=None):
    """Register the mobile API once.

    The API exposes public catalog lookup and authenticated, moderated barcode product submissions.
    """
    if "mobile_api.health" in app.view_functions:
        return app

    bp = Blueprint("mobile_api", __name__, url_prefix="/api/mobile")

    def image_url(product):
        if not product.image:
            return ""
        if product.image.startswith(("https://", "http://", "/")):
            return product.image
        return "/static/" + product.image.lstrip("/")

    def clean_query(value, max_length=100):
        return (value or "").strip()[:max_length]

    metadata_schema_ready = False

    def ensure_barcode_metadata_schema():
        """Add metadata columns to existing installations without requiring Alembic."""
        nonlocal metadata_schema_ready
        if metadata_schema_ready or ProductBarcode is None:
            return True
        try:
            from sqlalchemy import inspect
            inspector = inspect(db.engine)
            if "product_barcode" not in inspector.get_table_names():
                return False
            existing_columns = {column["name"] for column in inspector.get_columns("product_barcode")}
            migrations = {
                "external_url": "ALTER TABLE product_barcode ADD COLUMN external_url VARCHAR(900) NOT NULL DEFAULT ''",
                "image_attribution": "ALTER TABLE product_barcode ADD COLUMN image_attribution VARCHAR(200) NOT NULL DEFAULT ''",
                "category_name": "ALTER TABLE product_barcode ADD COLUMN category_name VARCHAR(300) NOT NULL DEFAULT ''",
                "attributes_json": "ALTER TABLE product_barcode ADD COLUMN attributes_json TEXT NOT NULL DEFAULT '{}'",
            }
            with db.engine.begin() as connection:
                for column_name, statement in migrations.items():
                    if column_name not in existing_columns:
                        connection.exec_driver_sql(statement)
            metadata_schema_ready = True
            return True
        except Exception:
            app.logger.exception("Could not upgrade barcode metadata schema")
            return False

    def safe_attributes_json(value, max_bytes=50000):
        """Serialize metadata without ever storing a truncated, invalid JSON document."""
        if not isinstance(value, (dict, list)):
            value = {}
        try:
            encoded = json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=str)
        except (TypeError, ValueError, OverflowError):
            encoded = "{}"
        if len(encoded.encode("utf-8")) <= max_bytes:
            return encoded
        preview = encoded
        compact = json.dumps({"truncated": True, "preview": preview}, ensure_ascii=False)
        while len(compact.encode("utf-8")) > max_bytes and preview:
            preview = preview[:max(1, len(preview) - 256)]
            compact = json.dumps({"truncated": True, "preview": preview}, ensure_ascii=False)
        return compact if len(compact.encode("utf-8")) <= max_bytes else '{"truncated":true}'

    def decode_attributes(raw):
        try:
            value = json.loads(raw or "{}")
            return value if isinstance(value, (dict, list)) else {}
        except (TypeError, ValueError):
            return {}

    def product_json(product, include_offers=False):
        data = {
            "id": product.id,
            "name": product.name,
            "description": product.description or "",
            "price": product.price or 0,
            "image": image_url(product),
            "category_id": product.category_id,
            "category": product.category.name if product.category else "",
        }
        if include_offers:
            offers = []
            rows = (
                db.session.query(Offer, Store)
                .join(Store, Offer.store_id == Store.id)
                .filter(
                    Offer.product_id == product.id,
                    Offer.in_stock.is_(True),
                    Offer.price > 0,
                    Store.active.is_(True),
                )
                .order_by(Offer.price.asc(), Offer.id.asc())
                .all()
            )
            for offer, store in rows:
                offers.append({
                    "id": offer.id,
                    "store_id": store.id,
                    "store": store.name,
                    "price": offer.price,
                    "url": offer.url or "",
                    "in_stock": bool(offer.in_stock),
                })
            data["offers"] = offers
            barcode_rows = getattr(product, "barcode_records", []) or []
            approved = next((row for row in barcode_rows if row.status == "approved"), None)
            if approved:
                data["barcode"] = approved.code
                data["brand"] = approved.brand or ""
                data["attributes"] = decode_attributes(getattr(approved, "attributes_json", "{}"))
                data["external_url"] = getattr(approved, "external_url", "") or ""
                data["image_attribution"] = getattr(approved, "image_attribution", "") or ""
                data["category"] = getattr(approved, "category_name", "") or ""
        return data

    def _gtin_checksum_valid(code):
        digits = [int(ch) for ch in code]
        check = digits.pop()
        total = sum(value * (3 if (len(digits) - index) % 2 else 1)
                    for index, value in enumerate(digits))
        return check == (10 - total % 10) % 10

    def normalize_barcode(raw):
        # Normalize separators and expand UPC-E to a canonical UPC-A identity.
        code = re.sub(r"[\s-]", "", str(raw or ""))
        if not code.isdigit():
            return None
        if len(code) == 8 and code[0] in "01":
            ns, a, b, c, d, e, f, check = code
            if f in "012":
                upca = ns + a + b + f + "0000" + c + d + e + check
            elif f == "3":
                upca = ns + a + b + c + "00000" + d + e + check
            elif f == "4":
                upca = ns + a + b + c + d + "00000" + e + check
            else:
                upca = ns + a + b + c + d + e + "0000" + f + check
            return upca if _gtin_checksum_valid(upca) else None
        if len(code) not in {8, 12, 13, 14}:
            return None
        return code if _gtin_checksum_valid(code) else None

    def external_barcode_lookup(code):
        # Free public sources are queried in category-aware order. No provider
        # is treated as a complete global product registry.
        # ISBN-13 books: Google Books and Open Library are public, keyless sources.
        if code.startswith(("978", "979")) and len(code) == 13:
            try:
                response = requests.get(
                    "https://www.googleapis.com/books/v1/volumes",
                    params={"q": "isbn:" + code, "maxResults": 1},
                    timeout=(2.5, 5),
                    headers={"User-Agent": "Kharidino/1.1"},
                )
                if response.status_code == 200:
                    books = response.json().get("items") or []
                    if books:
                        info = books[0].get("volumeInfo") or {}
                        name = (info.get("title") or "").strip()
                        if name:
                            image_links = info.get("imageLinks") or {}
                            image = image_links.get("thumbnail") or image_links.get("smallThumbnail") or ""
                            return {
                                "found": True, "source": "google_books", "barcode": code,
                                "name": name[:200],
                                "brand": (", ".join(info.get("authors") or []))[:160],
                                "description": (info.get("description") or "")[:1200],
                                "image": image.replace("http://", "https://", 1),
                                "image_attribution": "Google Books",
                                "category": ", ".join(info.get("categories") or [])[:300],
                                "quantity": str(info.get("pageCount") or "")[:100],
                                "external_url": info.get("infoLink") or ("https://books.google.com/books?vid=ISBN" + code),
                                "attributes": {
                                    "authors": info.get("authors") or [],
                                    "publisher": info.get("publisher") or "",
                                    "published_date": info.get("publishedDate") or "",
                                    "page_count": info.get("pageCount"),
                                    "language": info.get("language") or "",
                                    "isbn": code,
                                },
                            }
            except (requests.RequestException, ValueError, TypeError):
                pass
            try:
                response = requests.get(
                    "https://openlibrary.org/api/books",
                    params={"bibkeys": "ISBN:" + code, "format": "json", "jscmd": "data"},
                    timeout=(2.5, 5),
                    headers={"User-Agent": "Kharidino/1.1 (barcode product lookup)"},
                )
                if response.status_code == 200:
                    book = response.json().get("ISBN:" + code) or {}
                    name = (book.get("title") or "").strip()
                    if name:
                        cover = book.get("cover") or {}
                        authors = [a.get("name", "") for a in book.get("authors") or []]
                        return {
                            "found": True, "source": "open_library", "barcode": code,
                            "name": name[:200], "brand": ", ".join(authors)[:160],
                            "description": "", "image": cover.get("large") or cover.get("medium") or cover.get("small") or "",
                            "image_attribution": "Open Library",
                            "category": ", ".join(book.get("subjects") or [])[:300],
                            "quantity": str(book.get("number_of_pages") or "")[:100],
                            "external_url": book.get("url") or ("https://openlibrary.org/isbn/" + code),
                            "attributes": {
                                "authors": authors, "publisher": ", ".join(p.get("name", "") for p in book.get("publishers") or []),
                                "published_date": book.get("publish_date") or "", "page_count": book.get("number_of_pages"),
                                "isbn": code,
                            },
                        }
            except (requests.RequestException, ValueError, TypeError):
                pass

        providers = (
            ("open_food_facts", "https://world.openfoodfacts.org/api/v3/product/{code}"),
            ("open_products_facts", "https://world.openproductsfacts.org/api/v2/product/{code}.json"),
            ("open_beauty_facts", "https://world.openbeautyfacts.org/api/v2/product/{code}.json"),
            ("open_pet_food_facts", "https://world.openpetfoodfacts.org/api/v2/product/{code}.json"),
        )
        headers = {"User-Agent": "Kharidino/1.1 (https://github.com/amirhoseinmo8imi-hash/kharidino; barcode-lookup)"}
        for source, endpoint in providers:
            try:
                response = requests.get(endpoint.format(code=code), headers=headers, timeout=(2.5, 5))
                if response.status_code != 200:
                    continue
                payload = response.json()
                item = payload.get("product") if isinstance(payload, dict) else None
                if not isinstance(item, dict) or payload.get("status") not in {1, "success", "success_with_warnings"}:
                    continue
                name = (item.get("product_name_fa") or item.get("product_name") or item.get("product_name_en") or "").strip()
                image = (item.get("image_front_url") or item.get("image_url") or "").strip()
                if not name:
                    continue
                return {
                    "found": True,
                    "source": source,
                    "barcode": code,
                    "name": name[:200],
                    "brand": (item.get("brands") or "")[:160],
                    "description": (item.get("generic_name_fa") or item.get("generic_name") or item.get("quantity") or "")[:1200],
                    "image": image,
                    "image_attribution": "Open Facts community database",
                    "category": (item.get("categories") or "")[:300],
                    "quantity": (item.get("quantity") or "")[:100],
                    "external_url": "https://world.openfoodfacts.org/product/" + code,
                    "attributes": {
                        "manufacturer": item.get("manufacturing_places") or item.get("manufacturing_places_tags") or "",
                        "origins": item.get("origins") or "",
                        "countries": item.get("countries") or "",
                        "packaging": item.get("packaging") or "",
                        "ingredients": item.get("ingredients_text_fa") or item.get("ingredients_text") or "",
                        "allergens": item.get("allergens") or "",
                        "labels": item.get("labels") or "",
                        "stores": item.get("stores") or "",
                        "nutriments": item.get("nutriments") or {},
                        "nutrition_grade": item.get("nutrition_grade_fr") or item.get("nutriscore_grade") or "",
                    },
                }
            except (requests.RequestException, ValueError, TypeError):
                continue
        # Broad multi-category public catalogue. It aggregates general retail,
        # books, music, electronics, home, auto, clothing and other categories.
        # It is queried only after specialist Open Facts databases so their
        # richer ingredients/nutrition data is not lost.
        try:
            response = requests.get(
                "https://myproduct.guru/lookup/" + code + ".json",
                headers={"User-Agent": "Kharidino/1.1 (barcode product discovery)"},
                timeout=(2.5, 6),
            )
            if response.status_code == 200:
                payload = response.json()
                if isinstance(payload, dict):
                    name = (payload.get("name") or payload.get("product_name") or payload.get("title") or "").strip()
                    if name:
                        attrs = payload.get("attributes") or payload.get("technical_attributes") or {}
                        if not isinstance(attrs, (dict, list)):
                            attrs = {"raw_attributes": str(attrs)[:4000]}
                        attrs = {
                            "manufacturer": payload.get("manufacturer") or "",
                            "certainty": payload.get("certainty"),
                            "licenses": payload.get("licenses") or [],
                            "source_detail": payload.get("source") or "ProductGuru",
                            "attributes": attrs,
                        }
                        return {
                            "found": True,
                            "source": "productguru",
                            "barcode": code,
                            "name": name[:200],
                            "brand": (payload.get("brand") or "")[:160],
                            "description": (payload.get("description") or "")[:1200],
                            "image": (payload.get("image") or payload.get("image_url") or "")[:900],
                            "image_attribution": (payload.get("image_attribution") or "ProductGuru (image may not be provided)")[:200],
                            "category": (payload.get("category_name") or payload.get("category") or "")[:300],
                            "quantity": (payload.get("quantity") or "")[:100],
                            "external_url": (payload.get("web_url") or ("https://myproduct.guru/p/" + code))[:900],
                            "attributes": attrs,
                        }
        except (requests.RequestException, ValueError, TypeError):
            pass
        return {"found": False, "barcode": code}

    @bp.get("/barcode/<code>")
    def barcode_lookup(code):
        if ProductBarcode is not None and not ensure_barcode_metadata_schema():
            return jsonify({"error": "barcode_catalog_unavailable"}), 503
        normalized = normalize_barcode(code)
        if not normalized:
            return jsonify({"found": False, "error": "invalid_barcode", "message": "بارکد معتبر نیست."}), 400
        if ProductBarcode is not None:
            local = ProductBarcode.query.filter_by(code=normalized).first()
            if local and local.status == "approved" and local.product and local.product.active:
                return jsonify({
                    "found": True, "source": "kharidino", "barcode": normalized,
                    "brand": local.brand, "description": local.description,
                    "attributes": decode_attributes(getattr(local, "attributes_json", "{}")),
                    "external_url": getattr(local, "external_url", "") or "",
                    "image_attribution": getattr(local, "image_attribution", "") or "",
                    "category": getattr(local, "category_name", "") or "",
                    "product": product_json(local.product, include_offers=True),
                })
            if local and local.status == "pending":
                return jsonify({"found": False, "pending": True, "barcode": normalized,
                                "message": "این کالا برای بررسی فروشنده ثبت شده است."})
            if local and local.status == "not_found" and local.created_at and local.created_at >= datetime.utcnow() - timedelta(hours=6):
                return jsonify({"found": False, "barcode": normalized, "cached": True})
            if local and local.status == "external":
                return jsonify({
                    "found": True, "source": local.source, "barcode": normalized,
                    "name": local.product_name, "brand": local.brand,
                    "description": local.description, "image": local.image_url,
                    "attributes": decode_attributes(getattr(local, "attributes_json", "{}")),
                    "external_url": getattr(local, "external_url", "") or "",
                    "image_attribution": getattr(local, "image_attribution", "") or "",
                    "category": getattr(local, "category_name", "") or "",
                })
        result = external_barcode_lookup(normalized)
        if ProductBarcode is not None:
            cached = ProductBarcode.query.filter_by(code=normalized).first()
            cache_status = "external" if result.get("found") else "not_found"
            if cached and cached.status in {"external", "not_found"}:
                cached.status = cache_status
                cached.source = result.get("source", "lookup") or "lookup"
                cached.product_name = result.get("name", "")
                cached.brand = result.get("brand", "")
                cached.description = result.get("description", "")
                cached.image_url = result.get("image", "")
                cached.external_url = result.get("external_url", "")[:900]
                cached.image_attribution = result.get("image_attribution", "")[:200]
                cached.category_name = result.get("category", "")[:300]
                cached.attributes_json = safe_attributes_json(result.get("attributes") or {})
                cached.created_at = datetime.utcnow()
            elif not cached:
                cached = ProductBarcode(
                    code=normalized, status=cache_status, source=result.get("source", "lookup") or "lookup",
                    product_name=result.get("name", ""), brand=result.get("brand", ""),
                    description=result.get("description", ""), image_url=result.get("image", ""),
                    external_url=result.get("external_url", "")[:900],
                    image_attribution=result.get("image_attribution", "")[:200],
                    category_name=result.get("category", "")[:300],
                    attributes_json=json.dumps(result.get("attributes") or {}, ensure_ascii=False)[:50000],
                )
                db.session.add(cached)
            try:
                db.session.commit()
            except Exception:
                # A concurrent request may have cached the same unique GTIN.
                db.session.rollback()
                existing_cache = ProductBarcode.query.filter_by(code=normalized).first()
                if existing_cache:
                    result["cached"] = True
        return jsonify(result)

    @bp.post("/barcode/submit")
    def barcode_submit():
        if not session.get("user_id"):
            return jsonify({"error": "authentication_required", "message": "برای ثبت کالا ابتدا وارد حساب شو."}), 401
        if ProductBarcode is not None and not ensure_barcode_metadata_schema():
            return jsonify({"error": "barcode_catalog_unavailable"}), 503
        if ProductBarcode is None:
            return jsonify({"error": "barcode_catalog_unavailable"}), 503
        payload = request.get_json(silent=True) or request.form
        normalized = normalize_barcode(payload.get("barcode") or payload.get("code"))
        name = clean_query(payload.get("name"), 200)
        brand = clean_query(payload.get("brand"), 160)
        description = clean_query(payload.get("description"), 1200)
        image_url_value = clean_query(payload.get("image_url"), 900)
        raw_attributes = payload.get("attributes", {})
        if isinstance(raw_attributes, str):
            try:
                raw_attributes = json.loads(raw_attributes)
            except ValueError:
                raw_attributes = {}
        if not isinstance(raw_attributes, (dict, list)):
            raw_attributes = {}
        attributes_json = safe_attributes_json(raw_attributes)
        if not normalized or not name:
            return jsonify({"error": "barcode_and_name_required", "message": "بارکد معتبر و نام کالا الزامی است."}), 400
        if image_url_value and not image_url_value.startswith("https://"):
            return jsonify({"error": "invalid_image_url", "message": "آدرس تصویر باید امن و با https باشد."}), 400
        image_file = request.files.get("image")
        if image_file and image_file.filename:
            raw_image = image_file.read(5 * 1024 * 1024 + 1)
            if len(raw_image) > 5 * 1024 * 1024:
                return jsonify({"error": "image_too_large", "message": "حجم تصویر حداکثر ۵ مگابایت است."}), 413
            try:
                # imghdr was removed in Python 3.13+. Validate real file signatures.
                if raw_image.startswith(b"\xff\xd8\xff"):
                    image_format = "jpeg"
                elif raw_image.startswith(b"\x89PNG\r\n\x1a\n"):
                    image_format = "png"
                elif len(raw_image) >= 12 and raw_image[:4] == b"RIFF" and raw_image[8:12] == b"WEBP":
                    image_format = "webp"
                else:
                    raise ValueError("unsupported image format")
            except (TypeError, ValueError):
                return jsonify({"error": "invalid_image", "message": "فقط تصویر معتبر JPG، PNG یا WEBP پذیرفته می‌شود."}), 400
            extension = {"jpeg": ".jpg", "png": ".png", "webp": ".webp"}[image_format]
            # A matching file signature is not sufficient: malformed images and
            # decompression bombs must be rejected before writing to public static storage.
            try:
                from security_hardening import _validate_image
                image_file.stream.seek(0)
                _validate_image(image_file, extension.lstrip("."))
            except (ImportError, ValueError):
                return jsonify({"error": "invalid_image", "message": "فایل تصویر خراب یا نامعتبر است."}), 400
            relative_dir = Path("uploads") / "products" / "barcodes"
            destination_dir = Path(app.static_folder) / relative_dir
            destination_dir.mkdir(parents=True, exist_ok=True)
            filename = uuid.uuid4().hex + extension
            (destination_dir / filename).write_bytes(raw_image)
            image_url_value = str(relative_dir / filename).replace(chr(92), "/")
        existing = ProductBarcode.query.filter_by(code=normalized).first()
        if existing:
            if existing.status == "approved" and existing.product:
                return jsonify({"error": "product_already_exists", "product_id": existing.product_id}), 409
            if existing.status not in {"external", "not_found"}:
                return jsonify({"error": "submission_already_exists", "status": existing.status}), 409
            existing.status = "pending"
            existing.source = "seller"
            existing.submitted_by = session["user_id"]
            existing.product_name = name
            existing.brand = brand
            existing.description = description
            existing.attributes_json = attributes_json
            if image_url_value:
                existing.image_url = image_url_value
            submission = existing
        else:
            submission = ProductBarcode(
                code=normalized, status="pending", source="seller",
                submitted_by=session["user_id"], product_name=name, brand=brand,
                description=description, image_url=image_url_value,
                attributes_json=attributes_json,
            )
            db.session.add(submission)
        db.session.commit()
        return jsonify({"ok": True, "status": "pending", "barcode": normalized,
                        "message": "درخواست ثبت کالا برای بررسی مدیر ارسال شد."}), 201

    @bp.get("/barcode/submissions")
    def barcode_submissions():
        if ProductBarcode is None:
            return jsonify({"items": []}), 200
        user = db.session.get(__import__("app").User, session.get("user_id")) if session.get("user_id") else None
        if not user or user.role != "admin":
            return jsonify({"error": "admin_required"}), 403
        if not ensure_barcode_metadata_schema():
            return jsonify({"error": "barcode_catalog_unavailable"}), 503
        rows = ProductBarcode.query.filter_by(status="pending").order_by(ProductBarcode.created_at.asc()).limit(100).all()
        return jsonify({"items": [{
            "id": row.id, "barcode": row.code, "name": row.product_name,
            "brand": row.brand, "description": row.description, "image_url": row.image_url,
            "submitted_by": row.submitted_by,
            "attributes": decode_attributes(getattr(row, "attributes_json", "{}")),
            "external_url": getattr(row, "external_url", "") or "",
            "image_attribution": getattr(row, "image_attribution", "") or "",
            "category": getattr(row, "category_name", "") or "",
        } for row in rows]})

    @bp.post("/barcode/submissions/<int:submission_id>/approve")
    def barcode_submission_approve(submission_id):
        if ProductBarcode is None:
            return jsonify({"error": "barcode_catalog_unavailable"}), 503
        user = db.session.get(__import__("app").User, session.get("user_id")) if session.get("user_id") else None
        if not user or user.role != "admin":
            return jsonify({"error": "admin_required"}), 403
        if not ensure_barcode_metadata_schema():
            return jsonify({"error": "barcode_catalog_unavailable"}), 503
        row = ProductBarcode.query.filter_by(id=submission_id, status="pending").first_or_404()
        product = Product(name=row.product_name, description=row.description, price=0,
                          image=row.image_url, active=True)
        db.session.add(product)
        db.session.flush()
        row.product_id = product.id
        row.status = "approved"
        db.session.commit()
        return jsonify({"ok": True, "product_id": product.id, "barcode": row.code}), 201

    def current_mobile_user():
        from app import User
        user_id = session.get("user_id")
        return db.session.get(User, user_id) if user_id else None

    def cart_payload():
        raw = session.get("cart", {})
        if not isinstance(raw, dict):
            raw = {}
        clean = {}
        items = []
        total = 0
        for raw_id, raw_quantity in raw.items():
            try:
                product_id = int(raw_id)
                quantity = max(1, min(99, int(raw_quantity)))
            except (TypeError, ValueError):
                continue
            product = db.session.get(Product, product_id)
            if not product or not product.active:
                continue
            offers = (
                db.session.query(Offer.price)
                .join(Store, Offer.store_id == Store.id)
                .filter(Offer.product_id == product.id, Offer.in_stock.is_(True),
                        Offer.price > 0, Store.active.is_(True))
                .order_by(Offer.price.asc())
                .all()
            )
            unit_price = int(offers[0][0]) if offers else int(product.price or 0)
            subtotal = unit_price * quantity
            clean[str(product.id)] = quantity
            items.append({"product": product_json(product, include_offers=True),
                          "quantity": quantity, "unit_price": unit_price,
                          "subtotal": subtotal})
            total += subtotal
        if clean != raw:
            session["cart"] = clean
            session.modified = True
        return {"items": items, "count": sum(item["quantity"] for item in items),
                "total": total, "currency": "IRR"}

    @bp.get("/session")
    def mobile_session():
        user = current_mobile_user()
        if not user:
            return jsonify({"authenticated": False, "user": None})
        return jsonify({"authenticated": True, "user": {
            "id": user.id, "name": user.name, "email": user.email, "role": user.role
        }})

    @bp.post("/auth/register")
    def mobile_register():
        from app import User
        from werkzeug.security import generate_password_hash
        payload = request.get_json(silent=True) or {}
        name = clean_query(payload.get("name"), 120)
        email = clean_query(payload.get("email"), 254).lower()
        password = str(payload.get("password") or "")
        if (not name or not re.fullmatch(r"[^@\\s]+@[^@\\s]+\\.[^@\\s]+", email)
                or not 8 <= len(password) <= 128):
            return jsonify({"error": "invalid_registration",
                            "message": "نام، ایمیل معتبر و رمز عبور ۸ تا ۱۲۸ کاراکتری لازم است."}), 400
        if User.query.filter_by(email=email).first():
            return jsonify({"error": "email_exists", "message": "این ایمیل قبلاً ثبت شده است."}), 409
        local_first_admin = bool(app.config.get("KHARIDINO_ANDROID_LOCAL")) and User.query.filter_by(role="admin").count() == 0
        user = User(name=name, email=email, password=generate_password_hash(password),
                    role="admin" if local_first_admin else "user")
        db.session.add(user)
        db.session.commit()
        session.clear()
        session["user_id"] = user.id
        session["cart"] = {}
        session.modified = True
        return jsonify({"ok": True, "authenticated": True, "user": {
            "id": user.id, "name": user.name, "email": user.email, "role": user.role
        }}), 201

    @bp.post("/auth/login")
    def mobile_login():
        from app import User
        from werkzeug.security import check_password_hash
        payload = request.get_json(silent=True) or {}
        email = clean_query(payload.get("email"), 254).lower()
        password = str(payload.get("password") or "")
        user = User.query.filter_by(email=email).first() if email and password else None
        if not user or len(password) > 128 or not check_password_hash(user.password, password):
            return jsonify({"error": "invalid_credentials", "message": "ایمیل یا رمز عبور نادرست است."}), 401
        old_cart = session.get("cart", {})
        if not isinstance(old_cart, dict):
            old_cart = {}
        session.clear()
        session["user_id"] = user.id
        session["cart"] = old_cart
        session.modified = True
        return jsonify({"ok": True, "authenticated": True, "user": {
            "id": user.id, "name": user.name, "email": user.email, "role": user.role
        }})

    @bp.post("/auth/logout")
    def mobile_logout():
        session.clear()
        return jsonify({"ok": True, "authenticated": False})

    @bp.get("/cart")
    def mobile_cart():
        return jsonify(cart_payload())

    @bp.post("/cart/items/<int:product_id>")
    def mobile_cart_add(product_id):
        product = Product.query.filter_by(id=product_id, active=True).first()
        if not product:
            return jsonify({"error": "product_not_found"}), 404
        raw = session.get("cart", {})
        if not isinstance(raw, dict):
            raw = {}
        try:
            quantity = int(raw.get(str(product_id), 0)) + int((request.get_json(silent=True) or {}).get("quantity", 1))
        except (TypeError, ValueError):
            return jsonify({"error": "invalid_quantity"}), 400
        if quantity < 1 or quantity > 99:
            return jsonify({"error": "quantity_out_of_range"}), 400
        raw[str(product_id)] = quantity
        session["cart"] = raw
        session.modified = True
        return jsonify(cart_payload())

    @bp.put("/cart/items/<int:product_id>")
    def mobile_cart_update(product_id):
        payload = request.get_json(silent=True) or {}
        try:
            quantity = int(payload.get("quantity", 0))
        except (TypeError, ValueError):
            return jsonify({"error": "invalid_quantity"}), 400
        if quantity < 0 or quantity > 99:
            return jsonify({"error": "quantity_out_of_range"}), 400
        raw = session.get("cart", {})
        if not isinstance(raw, dict):
            raw = {}
        if quantity == 0:
            raw.pop(str(product_id), None)
        else:
            if not Product.query.filter_by(id=product_id, active=True).first():
                return jsonify({"error": "product_not_found"}), 404
            raw[str(product_id)] = quantity
        session["cart"] = raw
        session.modified = True
        return jsonify(cart_payload())

    @bp.delete("/cart/items/<int:product_id>")
    def mobile_cart_remove(product_id):
        raw = session.get("cart", {})
        if not isinstance(raw, dict):
            raw = {}
        raw.pop(str(product_id), None)
        session["cart"] = raw
        session.modified = True
        return jsonify(cart_payload())

    @bp.get("/account/capabilities")
    def mobile_capabilities():
        user = current_mobile_user()
        if not user:
            return jsonify({"authenticated": False, "role": None, "capabilities": []})
        capabilities = ["catalog", "cart", "orders", "profile"]
        if user.role in {"seller", "merchant", "admin"}:
            capabilities.append("seller")
        if user.role == "admin":
            capabilities.append("admin")
        return jsonify({"authenticated": True, "role": user.role, "capabilities": capabilities})

    @bp.get("/health")
    def health():
        return jsonify({"ok": True, "service": "kharidino-mobile-api"})

    @bp.get("/categories")
    def categories():
        rows = Category.query.filter_by(active=True).order_by(Category.name.asc()).all()
        return jsonify({"items": [{
            "id": c.id,
            "name": c.name,
            "icon": c.icon or "fa-box",
            "description": c.description or "",
        } for c in rows]})

    @bp.get("/products")
    def products():
        query = Product.query.filter_by(active=True)
        category_id = request.args.get("category_id", type=int)
        search = clean_query(request.args.get("q"))
        limit = min(max(request.args.get("limit", 50, type=int), 1), 100)
        offset = min(max(request.args.get("offset", 0, type=int), 0), 100_000)
        if category_id:
            query = query.filter_by(category_id=category_id)
        if search:
            query = query.filter(Product.name.ilike(f"%{search}%"))
        total = query.count()
        rows = query.order_by(Product.id.desc()).offset(offset).limit(limit).all()
        return jsonify({
            "items": [product_json(p) for p in rows],
            "total": total,
            "offset": offset,
            "limit": limit,
        })

    @bp.get("/products/<int:product_id>")
    def product_detail(product_id):
        product = Product.query.filter_by(id=product_id, active=True).first_or_404()
        return jsonify(product_json(product, include_offers=True))

    @bp.get("/compare")
    def compare_products():
        """Return the same active, in-stock store offers used by web comparison."""
        raw_ids = clean_query(request.args.get("ids"), 80)
        parts = [part.strip() for part in raw_ids.split(",") if part.strip()]
        if not 2 <= len(parts) <= 4:
            return jsonify({"error": "compare_requires_two_to_four_products"}), 400
        try:
            product_ids = [int(part) for part in parts]
        except ValueError:
            return jsonify({"error": "invalid_product_ids"}), 400
        if any(product_id <= 0 for product_id in product_ids) or len(set(product_ids)) != len(product_ids):
            return jsonify({"error": "invalid_product_ids"}), 400

        products_by_id = {
            product.id: product
            for product in Product.query.filter(
                Product.active.is_(True), Product.id.in_(product_ids)
            ).all()
        }
        missing = [product_id for product_id in product_ids if product_id not in products_by_id]
        if missing:
            return jsonify({"error": "products_not_found", "ids": missing}), 404

        items = []
        for product_id in product_ids:
            product = products_by_id[product_id]
            offers = (
                db.session.query(Offer, Store)
                .join(Store, Offer.store_id == Store.id)
                .filter(
                    Offer.product_id == product.id,
                    Offer.in_stock.is_(True),
                    Offer.price > 0,
                    Store.active.is_(True),
                )
                .order_by(Offer.price.asc(), Offer.id.asc())
                .all()
            )
            offer_items = [{
                "id": offer.id,
                "store_id": store.id,
                "store": store.name,
                "price": int(offer.price),
                "url": offer.url or "",
            } for offer, store in offers]
            prices = [item["price"] for item in offer_items]
            items.append({
                **product_json(product),
                "base_price": int(product.price or 0),
                "lowest_offer_price": min(prices) if prices else None,
                "highest_offer_price": max(prices) if prices else None,
                "offer_count": len(offer_items),
                "offers": offer_items,
            })
        return jsonify({"items": items, "count": len(items)})

    @bp.get("/search")
    def search_products():
        q = clean_query(request.args.get("q"))
        if not q:
            return jsonify({"items": [], "total": 0})
        rows = Product.query.filter(
            Product.active.is_(True),
            Product.name.ilike(f"%{q}%")
        ).order_by(Product.id.desc()).limit(50).all()
        return jsonify({"items": [product_json(p) for p in rows], "total": len(rows)})

    if "barcode_scan_page" not in app.view_functions:
        app.add_url_rule("/scan", endpoint="barcode_scan_page",
                         view_func=lambda: render_template("barcode_scan.html"), methods=["GET"])

    def barcode_admin_page():
        user = db.session.get(__import__("app").User, session.get("user_id")) if session.get("user_id") else None
        if not user or user.role != "admin":
            abort(403)
        return render_template("admin_barcode_submissions.html")

    if "admin_barcode_submissions_page" not in app.view_functions:
        app.add_url_rule("/admin/barcode-submissions", endpoint="admin_barcode_submissions_page",
                         view_func=barcode_admin_page, methods=["GET"])
    app.register_blueprint(bp)
    return app
