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
5. If no result is found, the user can suggest the product for moderation.

The Open Food Facts integration uses its current v3 product endpoint and returns available structured attributes such as ingredients, allergens, origins, packaging, labels and nutrition facts. Book lookup can return authors, publisher, publication date, page count, language and cover image from Google Books or Open Library. The app identifies itself with descriptive User-Agent headers. Community database coverage is incomplete; absence from these databases does not mean a barcode is invalid.

## Supported barcode formats

The browser camera reader requests EAN-13, EAN-8, UPC-A and ITF. The server validates numeric GTIN check digits before lookup. Manual entry remains available if the browser does not implement BarcodeDetector or camera permission is denied.

## Seller/user contribution

A signed-in user can submit a valid barcode, product name, brand, description and optional product image. Images are limited to 5 MB and accepted only when their file signature is JPEG, PNG or WEBP. A submission remains pending until an administrator reviews and approves it. Approval creates one Kharidino Product and connects its barcode record; the unique barcode constraint prevents duplicate submissions.

## Data attribution and limitations

External product details and images remain attributed to the Open Facts community database. Kharidino does not claim that every manufacturer's barcode has a public record. The public Open Facts API applies rate limits; positive matches are cached locally. Before production launch, review the provider's current data reuse terms and add any additional licensed barcode data providers required for broader non-food retail coverage.

## Android notes

The Android WebView requests camera permission only for the app's local loopback origin. The scanner uses the browser BarcodeDetector API where available and falls back to manual code entry otherwise. Device-level camera testing is required on supported Android System WebView versions before release.


## Free-first coverage strategy

The current implementation uses keyless public endpoints and does not require Google Cloud credentials. Google Books is used only for ISBN book identifiers; it is not a general product search engine. Open Library is a book-catalog fallback. Open Facts remains the community source for food, beauty, pet-food and general-products records.

There is no verified, comprehensive, permanently free global retail barcode registry. Electronics, clothing, home goods, auto parts and other categories may still return no match. In those cases Kharidino must clearly offer manual entry, seller submission and administrator approval rather than inventing product details. A later provider can be added behind the same lookup function if its API, free quota, terms and image rights are verified.

External data is source-attributed. Product images and fields may have separate reuse licenses; review the originating provider's current terms before bulk importing or redistributing records.