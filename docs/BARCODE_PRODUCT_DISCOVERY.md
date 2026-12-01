# Barcode product discovery

## User entry points

- Public scanner page: `/scan`
- Mobile API lookup: `GET /api/mobile/barcode/{code}`
- Authenticated product suggestion: `POST /api/mobile/barcode/submit`
- Admin queue: `/admin/barcode-submissions`
- Admin queue API: `GET /api/mobile/barcode/submissions`
- Admin approval: `POST /api/mobile/barcode/submissions/{id}/approve`

## Lookup order

1. Approved Kharidino barcode mapping.
2. Cached external product match.
3. For ISBN-13 books, query Google Books first and Open Library as a fallback (both public endpoints; no Google Cloud project or API key is required for these requests).
4. Query Open Facts product databases (food, general products, beauty, pet food).
5. Query ProductGuru as a broad multi-category fallback for home, auto, clothing, books, music, food, electronics, tools, toys, sports, beauty, office and pet products.
6. If no result is found, the user can suggest the product for moderation.

The Open Food Facts integration uses its current v3 product endpoint and returns available structured attributes such as ingredients, allergens, origins, packaging, labels and nutrition facts. Book lookup can return authors, publisher, publication date, page count, language and cover image from Google Books or Open Library. ProductGuru is the broad retail fallback; its public API is keyless, has a stated 60-request/minute fair-use limit, and may return identity, brand, manufacturer, category, technical attributes, certainty and source-license metadata. ProductGuru does not promise product images or prices. The app identifies itself with descriptive User-Agent headers. Community and aggregated database coverage is incomplete; absence from these databases does not mean a barcode is invalid.

## Supported barcode formats

The browser camera reader requests EAN-13, EAN-8, UPC-A and ITF. The server validates numeric GTIN check digits before lookup. Manual entry remains available if the browser does not implement BarcodeDetector or camera permission is denied.

## Seller/user contribution

A signed-in user can submit a valid barcode, product name, brand, description and optional product image. Images are limited to 5 MB and accepted only when their file signature is JPEG, PNG or WEBP. A submission remains pending until an administrator reviews and approves it. Approval creates one Kharidino Product and connects its barcode record; the unique barcode constraint prevents duplicate submissions.

## Data attribution and limitations

External matches are cached locally with their source URL, image attribution and structured attributes. Open Facts data requires source attribution and may carry ODbL share-alike obligations; ProductGuru returns per-source license metadata that is preserved with the cached record. Google Books and Open Library book metadata is identified by its source. Kharidino must show the source and respect the license of each field/image before bulk reuse or redistribution. ProductGuru currently supplies no prices and does not guarantee images.

## Android notes

The Android WebView requests camera permission only for the app's local loopback origin. The scanner uses the browser BarcodeDetector API where available and falls back to manual code entry otherwise. Device-level camera testing is required on supported Android System WebView versions before release.


## Free-first coverage strategy

The current implementation uses keyless public endpoints and does not require Google Cloud credentials. Google Books is used only for ISBN book identifiers; Open Library is a book-catalog fallback. Open Facts provides specialist food, beauty and pet-food fields. ProductGuru broadens lookup into home and garden, auto, clothing, books, music, food, electronics, DIY/tools, toys, sports, health/beauty, industrial, office, pet and baby categories.

The barcode metadata schema stores external URL, image attribution and JSON attributes. Existing installations are upgraded lazily on the first barcode API request by adding missing columns; no existing product or offer rows are deleted. The scanner displays returned attributes, and the admin review queue shows source links and metadata.

No public catalogue guarantees every barcode will match. For unknown products Kharidino offers manual entry, seller submission and administrator approval rather than inventing product details. All providers remain optional fallbacks behind the lookup function.

## Cache behaviour

Successful external matches and not-found results are cached in the barcode table. Not-found results are rechecked after six hours. Seller submissions can replace a cached not-found record and enter the normal administrator moderation queue. This reduces repeated requests for unknown barcodes while keeping newly contributed records eligible for review.
