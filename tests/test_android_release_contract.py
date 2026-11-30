from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_android_native_api_uses_the_embedded_flask_server_by_default():
    gradle = (ROOT / "mobile_app/android/app/build.gradle.kts").read_text(encoding="utf-8")
    activity = (ROOT / "mobile_app/android/app/src/main/java/com/kharidino/app/MainActivity.kt").read_text(encoding="utf-8")
    api = (ROOT / "mobile_app/android/app/src/main/java/com/kharidino/app/api/ApiClient.kt").read_text(encoding="utf-8")

    assert '"http://127.0.0.1:8765"' in gradle
    assert 'private val localUrl = "http://127.0.0.1:8765/"' in activity
    assert '.baseUrl(KHARIDINO_BASE_URL)' in api


def test_android_release_workflow_builds_and_uploads_both_variants():
    workflow = (ROOT / ".github/workflows/android-release.yml").read_text(encoding="utf-8")

    assert "gradle assembleDebug" in workflow
    assert "gradle assembleRelease" in workflow
    assert "kharidino-debug-apk" in workflow
    assert "kharidino-release-unsigned-apk" in workflow
    assert "if-no-files-found: error" in workflow


def test_android_app_version_increments_for_bundle_refresh():
    gradle = (ROOT / "mobile_app/android/app/build.gradle.kts").read_text(encoding="utf-8")

    assert "versionCode = 5" in gradle
    assert 'versionName = "1.0.3"' in gradle


def test_android_bundle_contains_the_runtime_payment_adapter():
    gradle = (ROOT / "mobile_app/android/app/build.gradle.kts").read_text(encoding="utf-8")
    payment = (ROOT / "payment.py").read_text(encoding="utf-8")

    assert 'from payment_gateways import NextPayGateway' in payment
    assert '"payment_gateways.py"' in gradle
