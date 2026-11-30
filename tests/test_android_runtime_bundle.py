"""Regression checks for the embedded Android runtime bundle and transport policy."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def test_android_bundle_uses_repository_root_and_checks_runtime_assets():
    gradle = (ROOT / "mobile_app/android/app/build.gradle.kts").read_text(encoding="utf-8")

    assert 'projectDir.resolve("../..").canonicalFile' in gradle
    assert 'projectDir.resolve("../../..").canonicalFile' not in gradle
    for required in (
        '"app.py"',
        '"run_kharidino.py"',
        '"templates/base.html"',
        '"static/js/main.js"',
        '"mobile_app/api/mobile_api.py"',
    ):
        assert required in gradle
    assert "Kharidino Android bundle is incomplete" in gradle


def test_android_cleartext_is_restricted_to_loopback_and_backup_is_disabled():
    manifest = (ROOT / "mobile_app/android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    network = (ROOT / "mobile_app/android/app/src/main/res/xml/network_security_config.xml").read_text(encoding="utf-8")

    assert 'android:allowBackup="false"' in manifest
    assert 'android:usesCleartextTraffic="true"' not in manifest
    assert 'android:networkSecurityConfig="@xml/network_security_config"' in manifest
    assert 'base-config cleartextTrafficPermitted="false"' in network
    assert re.search(
        r'<domain-config cleartextTrafficPermitted="true">\s*'
        r'<domain includeSubdomains="false">127\\.0\\.0\\.1</domain>',
        network,
    )
