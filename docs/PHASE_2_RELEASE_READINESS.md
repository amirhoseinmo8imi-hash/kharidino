# Kharidino phase-2 completion and release gate

This document distinguishes implemented repository workflows from external services and physical-device checks that cannot be truthfully completed by a source-code change alone.

## 1. Category tree and product data

- The category profile catalog includes 13 departments and a safe general fallback.
- Each department has explicit subcategories exposed as the `subcategory` facet.
- Seller product creation and editing use the selected category profile to render validated attributes.
- Existing product records are not auto-enriched with guessed specifications. Sellers must edit and save them, or use a reviewed import file.
- Before bulk import, export a backup and validate category IDs, SKU/barcode uniqueness, currency units, image references, and seller ownership.

## 2. Seller product edit workflow

- Seller dashboard edit controls prefill product name, description, category, price, URL, stock and saved structured attributes.
- Save reuses the existing `/seller/product/save` handler and `_owned_product` guard; the product ID is not treated as proof of ownership.
- Image replacement is optional; the existing upload remains unless a new image is uploaded.
- Test as seller A and attempt to edit seller B's product; expected result is 404/denial and no data change.

## 3. Checkout-to-order end-to-end test

Automated tests use the explicit test gateway and fake provider responses. They do not charge a real card. Run:

```bash
pytest -q
```

Required disposable-database smoke sequence:
1. Create a customer, approved seller, category and product/offer.
2. Add the offer to cart and submit checkout.
3. Confirm an order and seller sub-order are created with the expected line items and totals.
4. Start payment with `PAYMENT_TEST_MODE=1`; complete the test gateway approval.
5. Confirm payment is marked paid exactly once and order state transitions correctly.
6. Replay the callback; confirm no duplicate payment, order, journal entry or seller balance.
7. Mark seller order packed/shipped/delivered and confirm shipment tracking is visible only to the owning customer and seller.
8. Open invoice and confirm rial/toman presentation is consistent.
9. Exercise cancellation/return/refund paths and confirm journal reversal rules.

Never run destructive tests against production data.

## 4. Payments

The selected mode is sandbox/test. The embedded Android test build explicitly pins `PAYMENT_TEST_MODE=1` and `PAYMENT_PROVIDER=test`; its success callback is simulated and must never be treated as a bank payment. Production remains fail-closed unless the owner deliberately configures a real provider account/API key and callback domain in a secret manager. A NextPay adapter exists but is not used by the selected test build. Required production secrets and the callback/verification sequence are documented in `docs/PAYMENT_DEPLOYMENT.md`.

- Do not commit provider keys or signing secrets.
- Verify provider currency and amount units against the actual merchant contract before enabling live checkout.
- Complete one authorized low-value live transaction and verify callback, server-side verification, amount, order ID, reference, timeout and replay behavior.
- Refund state in the internal ledger is not proof of a real bank refund; a provider refund API adapter and verification are still required.

## 5. Shipping and tracking

The seller workflow now exposes a validated multi-carrier registry: Post, Tipax, Chapar and manual/other. Sellers select a carrier and enter its tracking code; status transitions and customer tracking views are supported. This is still manual tracking, not a live carrier-label or live tracking integration. Unknown carrier names are rejected rather than being presented as connected providers.

To activate a carrier integration, select the carrier(s), obtain merchant credentials and sandbox access, then implement and test:
- service/price quote,
- address validation,
- shipment creation and label,
- carrier tracking webhook/polling,
- signature verification and replay protection,
- cancellation/return label,
- failure/retry and reconciliation.

Until then, label manual tracking accurately and do not display fabricated live carrier events.

## 6. Accounting

The project contains seller ledger, settlement allocation, expense workspace and a double-entry journal module. Before production:
- reconcile opening balances and historical orders against a backup/export,
- confirm whether all stored amounts are rial or toman and convert only through an audited migration,
- test gross = seller net + platform fee for every order,
- verify journal debits and credits balance for payment, commission, refund, expense and settlement,
- verify settlement allocation cannot exceed available seller ledger,
- reconcile gateway references and bank statements,
- restrict exports and financial mutations to authorized roles.

No historical balances should be rewritten without a reviewed migration and backup.

## 7. Security and performance

Run the repository quality, Python, security and Android workflows. Also verify:
- production debug mode is off and strong secrets are configured,
- session cookies are Secure/HttpOnly/SameSite as appropriate behind HTTPS,
- CSRF protection is enabled for state-changing browser forms,
- seller/customer/admin ownership checks are tested on every object route,
- upload MIME/content/size checks and filename randomization are enforced,
- rate limits protect login, OTP, checkout, price alerts and expensive search,
- no credentials or personal data appear in logs,
- database indexes and query plans are checked against representative catalog sizes,
- cache invalidation and pagination are tested,
- backup restore is rehearsed.

A green static/security workflow is not a penetration test.

## 8. Android APK and Samsung S21 device test

The selected Android output is an unsigned test build. GitHub Actions workflow `.github/workflows/android-release.yml` builds debug and unsigned release variants without a keystore. A signed release requires the owner's signing keystore and passwords stored as GitHub Actions secrets; it is intentionally deferred. Never commit the keystore.

- Download the `kharidino-debug-apk` artifact from a successful Actions run.
- Install on the Samsung S21 and record Android version/build.
- Test clean install, upgrade preserving local data, first admin setup, login/logout, catalog, search, filters, product details, cart, checkout test mode, orders, seller screens, settings, offline launch, reconnect, image upload and invoice fallback.
- Check keyboard, RTL, font scaling, back navigation, screen rotation, memory pressure and crash logs.
- Confirm local embedded database is device-local. Cloud synchronization between website and APK is not implied by a successful APK build.

## Release decision

Do not mark the product production-ready until all CI workflows pass, the database smoke suite passes, live provider tests are signed off, security checks are reviewed, and a physical Samsung S21 test report is attached. Unsigned APKs are test builds only.
