import ast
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

    assert "versionCode = 6" in gradle
    assert 'versionName = "1.0.4"' in gradle


def test_android_bundle_contains_the_runtime_payment_adapter():
    gradle = (ROOT / "mobile_app/android/app/build.gradle.kts").read_text(encoding="utf-8")
    payment = (ROOT / "payment.py").read_text(encoding="utf-8")

    assert 'from payment_gateways import NextPayGateway' in payment
    assert '"payment_gateways.py"' in gradle


def test_android_bundle_includes_local_modules_imported_by_runtime_entrypoints():
    gradle = (ROOT / "mobile_app/android/app/build.gradle.kts").read_text(encoding="utf-8")

    for entrypoint in ("run_kharidino.py", "payment.py"):
        tree = ast.parse((ROOT / entrypoint).read_text(encoding="utf-8"))
        imported_roots = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported_roots.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported_roots.add(node.module.split(".")[0])

        for module in imported_roots:
            if (ROOT / f"{module}.py").is_file():
                assert f'"{module}.py"' in gradle, f"{module}.py is missing from the Android asset bundle"
            elif module == "mobile_app":
                assert 'include("mobile_app/api/**")' in gradle


def test_android_manifest_only_allows_cleartext_for_loopback():
    manifest = (ROOT / "mobile_app/android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    network = (ROOT / "mobile_app/android/app/src/main/res/xml/network_security_config.xml").read_text(encoding="utf-8")

    assert 'android:usesCleartextTraffic="false"' in manifest
    assert 'cleartextTrafficPermitted="false"' in network
    assert '<domain includeSubdomains="false">127.0.0.1</domain>' in network
