# Changelog

## [1.2.1] - 2026-12-28

### Changed

- The original frontend is back: templates, stylesheet, logo files and thumbnail as they were in 1.1.0. The 1.2.0 restyle is reverted in full.
- Kept from 1.2.0: the session fix for link creation and the security headers on every response.

## [1.2.0] - 2026-12-28

### Fixed

- Creating a link failed with `MissingGreenlet` outside the test suite. 1.1.0 dropped the `refresh` after commit, and the application's session factory still expired attributes on commit while the tests' did not. The factory now lives in `app.database.session_factory` with `expire_on_commit=False`, and the tests build their session from the same function.

### Changed

- The frontend is rebuilt: one stylesheet with every value in `:root`, a dark theme from `prefers-color-scheme`, serif headings, hairlines instead of panels, the short link in monospace with a copy button. The background grid, glow, fake statistics and step cards are gone. The home page states how codes, clicks and redirects work instead.
- The not found page says what went wrong and links home. It still returns 404.
- Tests read the short code with a regular expression, since the result page now carries the link in both `href` and text.

### Added

- Security headers on every response: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and `Strict-Transport-Security` over HTTPS. Two tests cover them and the 404 page.

### Removed

- The two logo SVGs in `app/static`. The header is a wordmark.

## [1.1.0] - 2026-12-28

### Fixed

- A redirect swallowed a failed click write and then refreshed a possibly detached object. It now commits and lets a failure surface.
- `DELETE /api/admin/links/{id}` used a core `DELETE` that could not cascade to click rows. It now loads the link with its clicks and deletes through the ORM, and returns 404 for an unknown id. The analytics endpoint also returns 404 for an unknown code.
- The admin key and dashboard password are compared in constant time.
- `compose.yaml` mapped host port 8000 to container port 80 while the app listens on 8000. It maps 8000 to 8000, waits on a database health check, and passes the connection URLs explicitly.

### Changed

- Tests run against PostgreSQL instead of SQLite, with tables truncated after each test. The latency test became a correctness test: 100 concurrent redirects must leave `click_count` at exactly 100. 23 tests.
- CI runs against a Postgres 16 service, applies and reverts the migrations, and builds the image. The image is on `python:3.14-slim`.
- Admin responses go through response models. The unknown-code page returns 404.
- README rewritten around how it works, the API, and the tests.

## [1.0.0] - 2026-10-11

First deployed version at snip-ly.xyz: base62 short codes from the row id, atomic click counting, sqladmin dashboard, JSON admin API behind `X-Admin-Key`.
