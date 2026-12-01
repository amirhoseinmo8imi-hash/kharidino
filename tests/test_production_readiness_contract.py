from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_release_signing_is_optional_and_uses_environment_secrets():
    gradle = (ROOT / "mobile_app/android/app/build.gradle.kts").read_text(encoding="utf-8")
    workflow = (ROOT / ".github/workflows/android-release.yml").read_text(encoding="utf-8")
    for key in ("ANDROID_KEYSTORE_PATH", "ANDROID_KEYSTORE_PASSWORD", "ANDROID_KEY_ALIAS", "ANDROID_KEY_PASSWORD"):
        assert key in gradle
    assert "releaseSigningReady" in gradle
    assert "ANDROID_KEYSTORE_BASE64" in workflow
    assert "apksigner verify" in workflow
    assert "kharidino-release-signed-apk" in workflow
    assert "kharidino-release-unsigned-apk" in workflow


def test_production_go_live_docs_disclose_external_service_boundaries():
    doc = (ROOT / "docs/PRODUCTION_GO_LIVE.md").read_text(encoding="utf-8")
    assert "not yet a client of a shared central" in doc
    assert "account email verification" in doc
    assert "SMS OTP is **not connected**" in doc
    assert "full translation" in doc


def test_release_workflow_requires_all_signing_secrets_before_marking_apk_signed():
    workflow = (ROOT / ".github/workflows/android-release.yml").read_text(encoding="utf-8")
    signing_step = workflow.split("      - name: Prepare release keystore", 1)[1].split("      - name: Build Release APK", 1)[0]
    for secret in ("ANDROID_KEYSTORE_BASE64", "ANDROID_KEYSTORE_PASSWORD", "ANDROID_KEY_ALIAS", "ANDROID_KEY_PASSWORD"):
        assert f"env.{secret} != ''" in signing_step
