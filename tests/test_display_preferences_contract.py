from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def test_display_preferences_are_loaded_globally_and_available_on_mobile():
    base = read("templates/base.html")
    assert "kharidino-display-preferences.css" in base
    assert "kharidino-display-preferences.js" in base
    assert 'id="kh-preferences-panel"' in base
    assert 'data-preferences-open' in base
    assert 'class="mobile-bottom-nav kh-app-bottom-nav"' in base
    assert 'data-preferences-open' in base


def test_display_preferences_cover_theme_typography_scale_and_accessibility():
    base = read("templates/base.html")
    script = read("static/js/kharidino-display-preferences.js")
    css = read("static/css/kharidino-display-preferences.css")
    for marker in ('data-pref-theme="light"', 'data-pref-theme="dark"', 'data-pref-theme="system"',
                   "data-pref-font", "data-pref-size", "data-pref-compact", "data-pref-motion",
                   "data-pref-reset"):
        assert marker in base
    for marker in ("localStorage", "kharidino-display-preferences", "prefers-color-scheme",
                   "kh-modern-dark", "kh-pref-compact", "kh-pref-reduced-motion"):
        assert marker in script
    assert "prefs.size=Math.max(90,Math.min(120" in script
    assert "prefs.theme='system'" in script
    assert "prefs.font='system'" in script
    assert "html{font-size:calc(16px * var(--kh-user-font-scale,1))}" in css


def test_theme_compatibility_layer_does_not_register_a_second_toggle_handler():
    theme = read("static/js/kharidino-theme.js")
    assert "kharidino-display-preferences" in theme
    assert "if(document.getElementById('kh-preferences-panel'))return;" in theme


def test_login_and_registration_use_csrf_and_server_side_form_contract():
    auth = read("templates/auth.html")
    app = read("app.py")
    assert 'name="csrf_token"' in auth
    assert 'name="email"' in auth
    assert 'name="password"' in auth
    assert 'name="name"' in auth
    assert '@app.route("/register", methods=["GET", "POST"])' in app
    assert '"/login",' in app
    assert "generate_password_hash(password)" in app
    assert "check_password_hash(" in app


def test_explore_view_uses_real_active_products_and_server_side_filters():
    app = read("app.py")
    template = read("templates/explore.html")
    route = app[app.index('def explore():'):app.index('@app.route("/admin/cinema"', app.index('def explore():'))]
    assert "Product.query.filter_by(active=True)" in route
    assert "Product.name.ilike(term)" in route
    assert "Product.category_id == selected_category.id" in route
    assert "price_low" in route and "price_high" in route
    assert "url_for('product_detail', product_id=product.id)" in template
    assert "lowest_price(product)" in template


def test_cinema_discovery_and_playback_require_active_licence_permissions():
    app = read("app.py")
    template = read("templates/cinema.html")
    route = app[app.index('def cinema():'):app.index('@app.route("/cinema/watch/<slug>"', app.index('def cinema():'))]
    player = app[app.index("def _render_licensed_cinema_player"):app.index('@app.route("/cinema/<slug>"', app.index("def _render_licensed_cinema_player"))]
    for marker in ('CinemaTitle.status == "published"', "CinemaProvider.active.is_(True)",
                   'CinemaLicense.status == "active"', "CinemaLicense.display_allowed.is_(True)",
                   "CinemaLicense.valid_until"):
        assert marker in route
    assert "CinemaLicense.streaming_allowed.is_(True)" in player
    assert "featured_titles" in template
    assert 'name="q"' in template
    assert "type='movie'" in template or "type=\"movie\"" in template


def test_authentication_backend_bounds_user_input():
    app = read("app.py")
    register = app[app.index('def register():'):app.index('@app.route(\n    "/login"', app.index('def register():'))]
    login = app[app.index('def login():'):app.index('# =========================================================', app.index('def login():'))]
    assert "len(email) <= 254" in register
    assert "re.fullmatch" in register
    assert "8 <= len(password) <= 128" in register
    assert "len(name) > 120" in register
    assert "len(password) > 128" in login


def test_settings_centre_exposes_language_storage_and_chat_preferences():
    base = read("templates/base.html")
    script = read("static/js/kharidino-settings-centre.js")
    css = read("static/css/kharidino-settings-centre.css")
    for marker in ("data-pref-language", "data-storage-value", "data-storage-clear",
                   "data-chat-enter", "data-chat-notify", "data-chat-sound", "data-chat-compact"):
        assert marker in base
    for marker in ("kharidino-language", "navigator.storage.estimate", "caches.keys",
                   "enterToSend", "Notification.requestPermission", "kh-chat-compact"):
        assert marker in script
    assert "kh-app-bottom-nav" in css
    assert "kh-modern-dark" in css


def test_mobile_navigation_uses_real_store_routes_and_search_focus():
    base = read("templates/base.html")
    assert "url_for('catalog_products')" in base
    assert "url_for('cart')" in base
    assert "data-focus-search" in base
