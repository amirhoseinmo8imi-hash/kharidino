# Android: Embedded Kharidino Website

The Android app packages the Flask runtime and starts it on the device. A public domain or hosting plan is not required for local pages.

## Runtime and included modules

- Chaquopy embeds Python 3.11.
- The app launches the production entry point, `run_kharidino.py`, so the catalog, mobile API, security, checkout, payment, order lifecycle, seller marketplace, fulfillment, accounting, profile, gaming and vehicle modules are registered.
- Gradle bundles the Python runtime modules, `mobile_app/api`, templates and static assets into the APK.
- First launch copies the bundle into app-private `filesDir/kharidino`.
- Flask listens on `127.0.0.1:8765` only; the WebView and native Retrofit API client both target this embedded service.
- WebView renders the actual Flask pages. External HTTP(S) links are opened outside the local WebView.
- SQLite, generated session secrets and uploaded files live in app-private storage. The app updates its bundled source when the app version changes, while preserving the local database and existing uploads.

## Initial data and accounts

The existing `run_kharidino.py` seed routine creates baseline settings, categories and demo catalog entries. Seed prices are examples, not live offers. On a standalone Android install, the first account registered on that device is granted the local admin role; hosted-site registration behavior is unchanged.

The production website database is not included in the repository or APK. Therefore, existing online users, orders, products, store records and settings are not automatically migrated into this standalone installation. Local accounts and records are device-local.

## What works offline, and what still needs a server

Local pages and SQLite-backed records can work offline on that device. This is not yet multi-device cloud synchronization. Payment settlement/callbacks, SMS/email delivery, remote password recovery, live price refresh, cloud AI/chat, external checkout, sending orders to merchants and synchronization between devices still require their external providers and a hosted backend/sync service. Orders created offline remain local to the device until that sync service is implemented.

Secure image uploads use the bundled Pillow package for MIME/content verification. The PDF invoice endpoint may still require ReportLab and Persian shaping packages not currently installed in the Android Python environment; HTML invoice views remain the supported local fallback.

## Build and validation

Open `mobile_app/android` in Android Studio with JDK 17 and Gradle 8.9, or run `gradle assembleDebug` from that directory. The first build needs internet to download Gradle, Android SDK and Chaquopy dependencies. The installed app does not need a public host to load embedded pages.

GitHub Actions builds both:
- `kharidino-debug-apk`: installable debug APK for device testing.
- `kharidino-release-unsigned-apk`: release variant build output, not ready for public distribution until it is signed with the release key.

A successful CI build verifies compilation and APK packaging. It does not replace installation and runtime testing on a physical Android phone.

## Security and future hosting

The embedded server binds to loopback only; WebView file/content access is disabled, mixed content is blocked, and third-party cookies are disabled. There is no hard-coded admin password. The first local account becomes the device's local admin; it is not automatically the central website administrator. A future authenticated sync/API layer is required before local records can safely synchronize with a hosted service.
