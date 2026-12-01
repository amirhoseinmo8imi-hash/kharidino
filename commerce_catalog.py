"""Catalog extensions inspired by the useful modular patterns in Django-Shop.

Security rule: all mutations remain POST-only and rely on Kharidino's global CSRF layer.
"""
from datetime import datetime, timezone
from flask import flash, redirect, render_template, request, url_for
from sqlalchemy import Table, Column, Integer, ForeignKey, func, exists, and_
from app import app, db, Product, Category, Store, Offer, GamingSubmission, admin_required, validate_external_url


def utcnow():
    """Return naive UTC for legacy database DateTime columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)



product_brand = Table(
    "kharidino_product_brand",
    db.metadata,
    Column("product_id", Integer, ForeignKey("product.id", ondelete="CASCADE"), primary_key=True),
    Column("brand_id", Integer, ForeignKey("kharidino_brand.id", ondelete="CASCADE"), primary_key=True),
    extend_existing=True,
)


class Brand(db.Model):
    __tablename__ = "kharidino_brand"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False, index=True)
    slug = db.Column(db.String(140), unique=True, nullable=False, index=True)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    products = db.relationship("Product", secondary=product_brand, backref="brands")


class ArticleCategory(db.Model):
    __tablename__ = "kharidino_article_category"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    slug = db.Column(db.String(140), unique=True, nullable=False)
    active = db.Column(db.Boolean, nullable=False, default=True)


article_product = Table(
    "kharidino_article_product",
    db.metadata,
    Column("article_id", Integer, ForeignKey("kharidino_article.id", ondelete="CASCADE"), primary_key=True),
    Column("product_id", Integer, ForeignKey("product.id", ondelete="CASCADE"), primary_key=True),
)


class Article(db.Model):
    __tablename__ = "kharidino_article"
    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey("kharidino_article_category.id"), nullable=True, index=True)
    title = db.Column(db.String(240), nullable=False)
    slug = db.Column(db.String(260), unique=True, nullable=False, index=True)
    excerpt = db.Column(db.String(500), default="")
    body = db.Column(db.Text, default="")
    image = db.Column(db.String(500), default="")
    seo_title = db.Column(db.String(240), default="")
    seo_description = db.Column(db.String(320), default="")
    published_at = db.Column(db.DateTime)
    active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    category = db.relationship("ArticleCategory", backref=db.backref("articles", lazy=True))
    products = db.relationship("Product", secondary=article_product, backref="related_articles")


class SiteBanner(db.Model):
    __tablename__ = "kharidino_site_banner"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False, default="بنر")
    position = db.Column(db.String(40), nullable=False, default="home")
    image = db.Column(db.String(500), nullable=False)
    target_url = db.Column(db.String(700), default="")
    starts_at = db.Column(db.DateTime)
    ends_at = db.Column(db.DateTime)
    active = db.Column(db.Boolean, nullable=False, default=True)


def _slug(value):
    value = "-".join((value or "").strip().lower().split())
    return "".join(ch for ch in value if ch.isalnum() or ch in "-_")[:140]


def _active_banners(position):
    now = utcnow()
    return SiteBanner.query.filter(
        SiteBanner.position == position,
        SiteBanner.active.is_(True),
        db.or_(SiteBanner.starts_at.is_(None), SiteBanner.starts_at <= now),
        db.or_(SiteBanner.ends_at.is_(None), SiteBanner.ends_at >= now),
    ).order_by(SiteBanner.id.desc()).all()


@app.context_processor
def inject_catalog_globals():
    return {"home_banners": _active_banners("home")}


@app.get("/catalog/products-extended", endpoint="catalog_products_extension")
def catalog_products():
    q = (request.args.get("q") or "").strip()[:100]
    brand_slug = (request.args.get("brand") or "").strip()[:140]
    category_id = (request.args.get("category") or "").strip()
    store_id = (request.args.get("store") or "").strip()
    stock = (request.args.get("stock") or "").strip()
    page_raw = (request.args.get("page") or "1").strip()
    page = int(page_raw) if page_raw.isdigit() else 1
    page = max(1, page)
    per_page = 24
    sort = (request.args.get("sort") or "newest").strip()
    try:
        min_price = max(0, int(request.args.get("min_price", "0") or 0))
        max_price = max(0, int(request.args.get("max_price", "0") or 0))
    except ValueError:
        min_price = max_price = 0

    query = Product.query.filter(Product.active.is_(True))
    if q:
        needle = f"%{q}%"
        query = query.filter(db.or_(Product.name.ilike(needle), Product.description.ilike(needle)))
    if brand_slug:
        brand = Brand.query.filter_by(slug=brand_slug, active=True).first()
        if brand:
            query = query.join(product_brand, product_brand.c.product_id == Product.id).filter(product_brand.c.brand_id == brand.id)
        else:
            query = query.filter(db.false())
    if category_id.isdigit():
        query = query.filter(Product.category_id == int(category_id))

    lowest_offer_price = (
        db.session.query(func.min(Offer.price))
        .join(Store, Offer.store_id == Store.id)
        .filter(
            Offer.product_id == Product.id,
            Offer.in_stock.is_(True),
            Store.active.is_(True),
            Offer.price > 0,
        )
        .correlate(Product)
        .scalar_subquery()
    )
    effective_price = func.coalesce(lowest_offer_price, Product.price)

    if store_id.isdigit():
        query = query.filter(
            exists().where(and_(
                Offer.product_id == Product.id,
                Offer.store_id == int(store_id),
                Offer.in_stock.is_(True),
                Offer.price > 0,
            ))
        )
    if stock == "available":
        query = query.filter(
            exists().where(and_(
                Offer.product_id == Product.id,
                Offer.in_stock.is_(True),
                Offer.price > 0,
            ))
        )
    elif stock == "unavailable":
        query = query.filter(
            ~exists().where(and_(
                Offer.product_id == Product.id,
                Offer.in_stock.is_(True),
                Offer.price > 0,
            ))
        )

    if min_price:
        query = query.filter(effective_price >= min_price)
    if max_price:
        query = query.filter(effective_price <= max_price)
    if sort == "price_low":
        query = query.order_by(effective_price.asc(), Product.id.desc())
    elif sort == "price_high":
        query = query.order_by(effective_price.desc(), Product.id.desc())
    elif sort == "name":
        query = query.order_by(Product.name.asc(), Product.id.desc())
    else:
        sort = "newest"
        query = query.order_by(Product.id.desc())

    total = query.count()
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    page = pagination.page

    def page_url(target_page):
        args = request.args.to_dict(flat=True)
        args["page"] = target_page
        return url_for("catalog_products_extension", **args)

    return render_template(
        "catalog_products.html",
        products=pagination.items,
        brands=Brand.query.filter_by(active=True).order_by(Brand.name.asc()).all(),
        categories=Category.query.filter_by(active=True).order_by(Category.name.asc()).all(),
        q=q, brand_slug=brand_slug, category_id=category_id, store_id=store_id,
        stock=stock, min_price=min_price, max_price=max_price, sort=sort,
        stores=Store.query.filter_by(active=True).order_by(Store.name.asc()).all(),
        total=total, page=page, per_page=per_page, pages=pagination.pages,
        has_prev=pagination.has_prev, has_next=pagination.has_next,
        prev_url=page_url(page - 1) if pagination.has_prev else "",
        next_url=page_url(page + 1) if pagination.has_next else "",
    )


@app.get("/gaming/catalog")
def gaming_market_catalog():
    """Specialized gaming marketplace with semantic filters, price range and stock."""
    q = (request.args.get("q") or "").strip()[:100]
    gaming_type = (request.args.get("type") or "").strip()[:40]
    platform = (request.args.get("platform") or "").strip()[:40]
    brand_slug = (request.args.get("brand") or "").strip()[:140]
    stock = (request.args.get("stock") or "").strip()[:20]
    sort = (request.args.get("sort") or "relevance").strip()[:30]
    try:
        min_price = max(0, int(request.args.get("min_price", "0") or 0))
        max_price = max(0, int(request.args.get("max_price", "0") or 0))
    except ValueError:
        min_price = max_price = 0
    page_raw = (request.args.get("page") or "1").strip()
    page = max(1, int(page_raw)) if page_raw.isdigit() else 1
    per_page = 24

    type_terms = {
        "console": ["کنسول", "playstation", "xbox", "nintendo", "پلی استیشن", "ایکس باکس"],
        "game": ["بازی", "game", "گیم", "ps5", "ps4", "xbox"],
        "gpu": ["کارت گرافیک", "gpu", "rtx", "radeon", "geforce"],
        "cpu": ["پردازنده", "cpu", "core i", "ryzen"],
        "monitor": ["مانیتور", "monitor", "144hz", "165hz", "240hz"],
        "keyboard": ["کیبورد", "keyboard"],
        "mouse": ["موس", "mouse"],
        "headset": ["هدست", "headphone", "headset"],
        "streaming": ["استریم", "میکروفون", "وبکم", "webcam", "microphone", "stream"],
        "chair": ["صندلی گیمینگ", "gaming chair"],
        "desk": ["میز گیمینگ", "gaming desk"],
        "accessory": ["کنترلر", "دسته", "گیم پد", "gamepad", "کابل", "لوازم جانبی"],
    }
    platform_terms = {
        "playstation": ["playstation", "پلی استیشن", "ps5", "ps4", "ps3"],
        "xbox": ["xbox", "ایکس باکس"],
        "nintendo": ["nintendo", "نینتندو", "switch"],
        "pc": ["pc", "کامپیوتر", "gaming pc", "ویندوز"],
        "mobile": ["موبایل", "اندروید", "ios", "mobile"],
        "universal": ["universal", "همه دستگاه‌ها", "عمومی"],
    }

    def term_filter(terms):
        conditions = []
        for term in terms:
            needle = f"%{term}%"
            conditions.extend([
                Product.name.ilike(needle),
                Product.description.ilike(needle),
                Category.name.ilike(needle),
            ])
        return db.or_(*conditions)

    query = Product.query.join(Category, isouter=True).filter(Product.active.is_(True))

    if q:
        query = query.filter(term_filter([q]))

    # The gaming hub is intentionally keyword-driven so it works with today's
    # catalog without forcing a risky database migration. Only products that
    # look gaming-related in product/category text are included.
    gaming_terms = sorted({
        term for terms in type_terms.values() for term in terms
    } | {
        term for terms in platform_terms.values() for term in terms
    } | {"گیمینگ", "gaming", "گیمر", "گیمرها"}
    )
    query = query.filter(term_filter(gaming_terms))

    if gaming_type in type_terms:
        query = query.filter(term_filter(type_terms[gaming_type]))
    if platform in platform_terms:
        query = query.filter(term_filter(platform_terms[platform]))

    if brand_slug:
        brand = Brand.query.filter_by(slug=brand_slug, active=True).first()
        if brand:
            query = query.join(product_brand, product_brand.c.product_id == Product.id).filter(product_brand.c.brand_id == brand.id)
        else:
            query = query.filter(db.false())

    lowest_offer_price = (
        db.session.query(func.min(Offer.price))
        .join(Store, Offer.store_id == Store.id)
        .filter(
            Offer.product_id == Product.id,
            Offer.in_stock.is_(True),
            Store.active.is_(True),
            Offer.price > 0,
        )
        .correlate(Product)
        .scalar_subquery()
    )
    effective_price = func.coalesce(lowest_offer_price, Product.price)

    if stock == "available":
        query = query.filter(exists().where(and_(
            Offer.product_id == Product.id,
            Offer.in_stock.is_(True),
            Offer.price > 0,
        )))
    elif stock == "unavailable":
        query = query.filter(~exists().where(and_(
            Offer.product_id == Product.id,
            Offer.in_stock.is_(True),
            Offer.price > 0,
        )))
    if min_price:
        query = query.filter(effective_price >= min_price)
    if max_price:
        query = query.filter(effective_price <= max_price)

    if sort == "price_low":
        query = query.order_by(effective_price.asc(), Product.id.desc())
    elif sort == "price_high":
        query = query.order_by(effective_price.desc(), Product.id.desc())
    elif sort == "name":
        query = query.order_by(Product.name.asc(), Product.id.desc())
    else:
        sort = "relevance"
        query = query.order_by(Product.id.desc())

    total = query.count()
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    def page_url(target_page):
        args = request.args.to_dict(flat=True)
        args["page"] = target_page
        return url_for("gaming_market_catalog", **args)

    community_games = GamingSubmission.query.filter_by(status="approved").order_by(GamingSubmission.created_at.desc()).limit(12).all()

    return render_template(
        "gaming_hub.html",
        products=pagination.items,
        community_games=community_games,
        total=total,
        page=page,
        pages=pagination.pages,
        has_prev=pagination.has_prev,
        has_next=pagination.has_next,
        prev_url=page_url(page - 1) if pagination.has_prev else "",
        next_url=page_url(page + 1) if pagination.has_next else "",
        q=q,
        gaming_type=gaming_type,
        platform=platform,
        brand_slug=brand_slug,
        stock=stock,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
        gaming_types=[
            ("", "همه محصولات"),
            ("console", "کنسول"),
            ("game", "بازی"),
            ("gpu", "کارت گرافیک"),
            ("cpu", "پردازنده"),
            ("monitor", "مانیتور"),
            ("keyboard", "کیبورد"),
            ("mouse", "موس"),
            ("headset", "هدست"),
            ("streaming", "استریم"),
            ("chair", "صندلی گیمینگ"),
            ("desk", "میز گیمینگ"),
            ("accessory", "لوازم جانبی"),
        ],
        platforms=[
            ("", "همه پلتفرم‌ها"),
            ("playstation", "PlayStation"),
            ("xbox", "Xbox"),
            ("nintendo", "Nintendo"),
            ("pc", "PC"),
            ("mobile", "موبایل"),
            ("universal", "عمومی"),
        ],
        brands=Brand.query.filter_by(active=True).order_by(Brand.name.asc()).all(),
    )


@app.get("/magazine")
def magazine():
    articles = Article.query.filter(
        Article.active.is_(True),
        db.or_(Article.published_at.is_(None), Article.published_at <= utcnow()),
    ).order_by(Article.published_at.desc().nullslast(), Article.id.desc()).all()
    return render_template("magazine.html", articles=articles)


@app.get("/magazine/<slug>")
def magazine_article(slug):
    article = Article.query.filter_by(slug=slug, active=True).first_or_404()
    if article.published_at and article.published_at > utcnow():
        return ("Not Found", 404)
    return render_template("magazine_article.html", article=article)


@app.route("/admin/catalog/brands", methods=["GET", "POST"])
@admin_required
def admin_brands():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()[:120]
        slug = _slug(request.form.get("slug") or name)
        if not name or not slug or Brand.query.filter(db.or_(Brand.name == name, Brand.slug == slug)).first():
            flash("نام یا شناسه برند نامعتبر یا تکراری است.", "danger")
            return redirect(url_for("admin_brands"))
        db.session.add(Brand(name=name, slug=slug))
        db.session.commit()
        flash("برند ایجاد شد.", "success")
    return render_template("admin_brands.html", brands=Brand.query.order_by(Brand.id.desc()).all())


@app.post("/admin/catalog/brands/<int:brand_id>/toggle")
@admin_required
def toggle_brand(brand_id):
    brand = db.session.get(Brand, brand_id)
    if not brand:
        return ("Not Found", 404)
    brand.active = not brand.active
    db.session.commit()
    return redirect(url_for("admin_brands"))


@app.route("/admin/catalog/articles", methods=["GET", "POST"])
@admin_required
def admin_articles():
    categories = ArticleCategory.query.order_by(ArticleCategory.name.asc()).all()
    if request.method == "POST":
        title = (request.form.get("title") or "").strip()[:240]
        slug = _slug(request.form.get("slug") or title)
        body = (request.form.get("body") or "").strip()
        category_id = request.form.get("category_id")
        if not title or not slug or not body or Article.query.filter_by(slug=slug).first():
            flash("عنوان، شناسه و متن مقاله الزامی و شناسه باید یکتا باشد.", "danger")
            return redirect(url_for("admin_articles"))
        category = db.session.get(ArticleCategory, int(category_id)) if category_id and category_id.isdigit() else None
        db.session.add(Article(title=title, slug=slug, body=body, excerpt=(request.form.get("excerpt") or "").strip()[:500], category=category, published_at=utcnow()))
        db.session.commit()
        flash("مقاله منتشر شد.", "success")
    return render_template("admin_articles.html", articles=Article.query.order_by(Article.id.desc()).all(), categories=categories)


@app.post("/admin/catalog/articles/category")
@admin_required
def admin_article_category():
    name = (request.form.get("name") or "").strip()[:120]
    slug = _slug(request.form.get("slug") or name)
    if not name or not slug or ArticleCategory.query.filter(db.or_(ArticleCategory.name == name, ArticleCategory.slug == slug)).first():
        flash("دسته مقاله نامعتبر یا تکراری است.", "danger")
    else:
        db.session.add(ArticleCategory(name=name, slug=slug))
        db.session.commit()
        flash("دسته مقاله ایجاد شد.", "success")
    return redirect(url_for("admin_articles"))


@app.route("/admin/catalog/banners", methods=["GET", "POST"])
@admin_required
def admin_banners():
    if request.method == "POST":
        title = (request.form.get("title") or "بنر").strip()[:160]
        position = (request.form.get("position") or "home").strip()[:40]
        image = (request.form.get("image") or "").strip()[:500]
        try:
            target_url = validate_external_url(request.form.get("target_url") or "")
        except ValueError as exc:
            flash(str(exc), "danger")
            return redirect(url_for("admin_banners"))
        if not image or position not in {"home", "category", "product", "campaign"}:
            flash("تصویر و جایگاه بنر الزامی است.", "danger")
            return redirect(url_for("admin_banners"))
        db.session.add(SiteBanner(title=title, position=position, image=image, target_url=target_url, active=True))
        db.session.commit()
        flash("بنر ذخیره شد.", "success")
    return render_template("admin_banners.html", banners=SiteBanner.query.order_by(SiteBanner.id.desc()).all())


@app.post("/admin/catalog/banners/<int:banner_id>/toggle")
@admin_required
def toggle_banner(banner_id):
    banner = db.session.get(SiteBanner, banner_id)
    if not banner:
        return ("Not Found", 404)
    banner.active = not banner.active
    db.session.commit()
    return redirect(url_for("admin_banners"))


def apply_catalog_extensions(flask_app):
    flask_app.jinja_env.globals["catalog_brand_count"] = lambda: Brand.query.filter_by(active=True).count()
