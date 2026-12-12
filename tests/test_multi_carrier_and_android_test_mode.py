from shipping_carriers import CARRIERS, carrier_options, resolve_carrier


def test_multi_carrier_registry_exposes_supported_carriers():
    assert {"post", "tipax", "chapar", "manual"} == set(CARRIERS)
    assert {item["code"] for item in carrier_options()} == set(CARRIERS)


def test_carrier_codes_are_normalized_and_return_display_labels():
    assert resolve_carrier(" TIPAX ")["label"] == "تیپاکس"
    assert resolve_carrier("post")["tracking_mode"] == "manual"


def test_unknown_carriers_are_rejected_instead_of_stored_as_fake_integrations():
    assert resolve_carrier("fake-live-carrier") is None
    assert resolve_carrier("") is None


def test_android_embedded_server_forces_test_payment_gateway():
    from pathlib import Path
    source = (Path(__file__).resolve().parents[1] / "mobile_app/android/app/src/main/python/android_server.py").read_text(encoding="utf-8")
    assert 'os.environ["PAYMENT_TEST_MODE"] = "1"' in source
    assert 'os.environ["PAYMENT_PROVIDER"] = "test"' in source
