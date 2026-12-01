# Kharidino production go-live and integration checklist

This document separates implemented code from services that require operator-owned credentials, a hosted service, or real-device validation. A green build does not mean that external services are connected.

## 1. Secret and environment setup

1. Copy `.env.example` to a private `.env` on the deployment host.
2. Generate a unique long random `KHARIDINO_SECRET_KEY`; do not reuse the development key.
3. Set `KHARIDINO_PRODUCTION=1` and `FLASK_ENV=production` behind HTTPS.
4. Keep `.env`, database files, uploaded customer files, signing keystores and backups out of Git.
5. Configure secrets in the hosting provider's secret manager, not in source files or client-side JavaScript.

## 2. Database and central service

- SQLite is the zero-configuration local/development default.
- Set `DATABASE_URL` to a managed PostgreSQL connection string for a hosted deployment.
- Take a database backup before the first production start and before every schema change.
- Run the app's schema initialization/migration process in a staging copy first; verify users, products, offers, orders, seller records, cinema rights and notifications before cutover.
- Use HTTPS, a persistent volume for uploads, scheduled backups, monitoring and a tested restore procedure.
- Do not point multiple production instances at a local SQLite file.

**Android boundary:** the current Android APK starts its own embedded Flask process and local SQLite database. It is not yet a client of a shared central account/catalog/order database, and installing it does not migrate the website's users or orders. Do not promise cross-device account/order synchronization until a central API, authentication exchange, conflict policy, idempotent outbox and end-to-end tests are implemented.

## 3. Email

Invoice email delivery already reads these variables:
- `KHARIDINO_SMTP_HOST`
- `KHARIDINO_SMTP_PORT` (normally 587)
- `KHARIDINO_SMTP_USER`
- `KHARIDINO_SMTP_PASSWORD`
- `KHARIDINO_SMTP_FROM`
- `KHARIDINO_SMTP_SSL` (0 for STARTTLS, 1 for implicit TLS)

Before production, verify the sender/domain with the mail provider, SPF, DKIM and DMARC, then send a test invoice to an address you control and inspect delivery/bounce logs.

**Not yet implemented:** account email verification and passwordless email login. SMTP invoice delivery must not be described as account verification.

## 4. Payments

- Default `PAYMENT_PROVIDER=disabled` fails closed; do not switch it to test mode in production.
- The current adapter supports NextPay when `PAYMENT_PROVIDER=nextpay` and `NEXTPAY_API_KEY` are configured.
- Store the API key only in the host's secret manager.
- Confirm merchant onboarding, currency/unit expectations, callback URL reachability over HTTPS, refund handling and reconciliation with the provider before accepting real payments.
- Run successful, cancelled, failed, duplicate-callback and timeout scenarios in the provider's sandbox first.
- Never mark an order paid based only on a browser redirect; server-side verification is required.

## 5. Android release signing

The workflow creates a signed Release APK only when all signing secrets are available. Otherwise it deliberately produces an unsigned Release APK.

Create a private Android upload/release keystore and configure these GitHub Actions secrets:
- `ANDROID_KEYSTORE_BASE64`: base64 encoding of the keystore file.
- `ANDROID_KEYSTORE_PASSWORD`: keystore password.
- `ANDROID_KEY_ALIAS`: key alias.
- `ANDROID_KEY_PASSWORD`: key password.

Keep a secure offline backup of the keystore and passwords. Losing the signing key can prevent updates to the installed app. Never upload the keystore to the repository or share it in chat. After CI, verify the signed artifact with Android's `apksigner`, install it on a physical Android device, and test camera permission, barcode scan, uploads, downloads, back navigation, offline launch, data persistence after app update and low-storage behavior.

## 6. SMS and phone verification

SMS OTP is **not connected** in this branch. No SMS provider or phone-verification flow is enabled. To implement it safely, choose a provider available for the target countries, obtain credentials, define supported phone formats and sender IDs, then add server-generated short-lived OTPs, hashed-at-rest codes, per-phone/IP rate limits, resend cooldowns, attempt limits, expiry, replay prevention and audit events. Do not store provider credentials in Android.

## 7. Translation

The current language preference translates the shared navigation/settings shell only. Product, checkout, cinema, seller, admin, notification and account pages still need a full translation catalogue and review. Do not claim complete English localization yet. Translation must preserve Persian RTL and English LTR layout, currency/date formatting and validation messages.

## 8. Offline and synchronization

The embedded Android server allows the app's local pages to open without a public domain. It does not create cross-device synchronization. A safe sync implementation requires:
- a central authenticated API and stable user identity;
- versioned local cache records and freshness timestamps;
- an outbox with idempotency keys, retry/backoff and visible pending/synced/failed states;
- server-authoritative validation for stock, prices, permissions, orders and payments;
- conflict resolution and logout/account-switch isolation;
- no offline confirmation of payment, inventory reservation or privileged admin actions.

## 9. Go-live acceptance checklist

- [ ] Staging PostgreSQL backup/restore test passed.
- [ ] Production secret key and HTTPS configured.
- [ ] SMTP test invoice delivered and SPF/DKIM/DMARC checked.
- [ ] Payment sandbox lifecycle and callback replay tests passed.
- [ ] Android release artifact signed and verified.
- [ ] Physical-device smoke test completed on supported Android versions.
- [ ] Admin account bootstrap and recovery process reviewed.
- [ ] Privacy policy, terms, refund policy and licensed cinema rights reviewed.
- [ ] Monitoring, error reporting, backup schedule and incident contact configured.
- [ ] SMS verification, full English translation and cloud sync remain disabled until their dedicated implementation and acceptance tests are complete.
