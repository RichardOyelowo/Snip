# Changelog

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
