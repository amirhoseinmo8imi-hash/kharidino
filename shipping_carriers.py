"""Carrier catalog for Kharidino's multi-carrier seller workflow.

This is a validated carrier selection registry, not a live carrier API adapter.
Tracking codes remain seller-entered until a carrier integration is configured.
"""

CARRIERS = {
    "post": {"label": "پست ایران", "tracking_mode": "manual"},
    "tipax": {"label": "تیپاکس", "tracking_mode": "manual"},
    "chapar": {"label": "چاپار", "tracking_mode": "manual"},
    "manual": {"label": "سایر / ارسال توافقی", "tracking_mode": "manual"},
}


def resolve_carrier(value):
    """Return a normalized carrier record; reject unknown provider names."""
    key = str(value or "").strip().lower()
    if key not in CARRIERS:
        return None
    return {"code": key, **CARRIERS[key]}


def carrier_options():
    """Stable serializable options for seller and checkout UIs."""
    return [{"code": key, **value} for key, value in CARRIERS.items()]
