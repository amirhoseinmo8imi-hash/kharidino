from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def test_notification_centre_has_user_scoped_routes_and_preferences():
    app = read("app.py")
    assert "class UserNotification(db.Model)" in app
    assert 'recipient_id=session["user_id"]' in app
    assert '@app.get("/api/notifications")' in app
    assert '@app.post("/api/notifications/<int:notification_id>/read")' in app
    assert '@app.post("/api/notifications/read-all")' in app
    assert '@app.post("/api/notification-preferences")' in app
    assert "dedupe_key" in app and "target_url" in app


def test_order_and_vehicle_chat_events_create_notifications():
    app = read("app.py")
    chat = read("vehicle_chat.py")
    assert "create_user_notification(" in app
    assert "order-created-" in app
    assert "order-{order.id}-status-" in app
    assert "kharidino_notify_user" in app
    assert "vehicle-chat-message-" in chat


def test_notification_centre_is_linked_and_has_read_controls():
    base = read("templates/base.html")
    profile = read("templates/profile.html")
    page = read("templates/notifications.html")
    script = read("static/js/kharidino-notification-centre.js")
    assert "notifications_page" in base and "notifications_page" in profile
    assert "data-notification-unread" in base
    assert "data-notification-read-all" in page
    assert "/api/notification-preferences" in script
