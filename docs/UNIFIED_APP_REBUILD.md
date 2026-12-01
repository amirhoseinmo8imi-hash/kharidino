# Kharidino unified application rebuild

Status: approved direction; implementation is incremental and must preserve the current production-safe flows.

## Product goal

Deliver one Kharidino product with the same information architecture, visual language, navigation, business rules and account experience on desktop web, mobile web/PWA and Android. A customer must not encounter a different catalog, price, cart, order state or profile merely because they changed device.

## Architecture decision

### Shared experience first

- Keep one canonical responsive customer experience and design system. The same routes, components, typography, spacing, colors, validation messages and navigation must be used on web and Android.
- The current Flask/Jinja storefront is the canonical UI during migration. The Android package must render that same UI, not implement a second divergent set of screens.
- The Android container is a delivery/runtime shell only. Native capabilities (secure credential storage, file chooser, notifications, share, deep links, network state and back navigation) are bridged through a small, tested interface.
- Do not maintain a second copy of product, checkout, payment or order business rules in Android.

### Shared backend

- One central production API/database is authoritative for identities, catalog, offers, cart, orders, payments, seller accounts, cinema metadata, entitlements and admin actions.
- Android local storage is a cache and an offline outbox, not a second authoritative commerce database.
- Mutations that affect money, inventory, order state, permissions or licensed content require server validation. Offline mode may queue safe intents but must never claim that a payment or order is confirmed before server acknowledgement.
- Keep SQLite as the local development/offline fallback. Production PostgreSQL is configured with DATABASE_URL, with migrations and compatibility tests before deployment.

### Offline and sync rules

- Cache public catalog and static UI with explicit freshness metadata.
- Persist pending user actions in an outbox with stable idempotency keys, creation time, payload version and retry state.
- Replay only supported actions after authentication/network restoration; show pending/synced/failed states.
- Do not queue payment confirmation, inventory reservation or privileged admin actions as if they were completed offline.
- Conflict resolution must be explicit; server state wins for inventory, prices, payment, permissions and order lifecycle.

## Rebuild phases

1. **Inventory and contracts:** enumerate every public, customer, seller, admin and cinema route; map each route to models, permissions, side effects and tests. Freeze current behavior with regression tests.
2. **Design system:** consolidate tokens and shared responsive components; remove legacy CSS only after route coverage and visual regression checks prove it is unused.
3. **Backend boundaries:** move route groups and services out of app.py behind stable interfaces; preserve existing URLs and database records. Add schema migrations rather than destructive table recreation.
4. **API parity:** expose authenticated, versioned APIs for profile, cart, checkout preflight, orders, seller operations and permitted admin operations. Reuse existing service functions and state machines; never duplicate business logic.
5. **Android shared client:** replace the local-only data assumption with a configurable central API client and session handling. Add offline cache/outbox with safe retry semantics. Keep the same canonical UI.
6. **Verification:** Python/security/quality CI, Android debug+release build, API contract tests, migration tests, accessibility checks, responsive visual tests and device smoke tests.
7. **Release:** publish a signed APK/AAB only after signing credentials are configured and device tests pass. Unsigned artifacts are test builds only.

## Non-negotiable safeguards

- Work on the feature branch and keep the draft PR open until explicit approval.
- Never delete or overwrite user data, uploads, product images, database files or existing business flows as part of a UI refactor.
- Never silently replace a real payment integration with a test gateway.
- Never claim an order/payment succeeded based only on local UI state.
- No production database migration without a backup, reversible migration plan and verified restore.
- Each phase must end with CI evidence and a concise change log.
