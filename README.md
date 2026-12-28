<div align="center">

# <img src="images/logo.svg" width="500">

[![CI](https://github.com/RichardOyelowo/Snip/actions/workflows/ci.yml/badge.svg)](https://github.com/RichardOyelowo/Snip/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.14-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.129-green.svg)](https://fastapi.tiangolo.com/)

A URL shortener with click analytics. FastAPI, async SQLAlchemy on asyncpg, PostgreSQL, server-rendered Jinja2 pages, and a sqladmin dashboard. No accounts, no JavaScript framework, one container.

[![](https://img.shields.io/badge/Snip-snip--ly.xyz-e6be64?style=for-the-badge&logo=googlechrome&logoColor=white)](https://snip-ly.xyz)

![Snip Thumbnail](images/thumbnail.png)

</div>

## How it works

**Short codes are the row id in base62.** A new link is flushed to get its id, the id is encoded with the alphabet `0-9A-Za-z`, and the code is written back in the same transaction. Codes are unique by construction, there is no random generation and no collision retry, and they grow slowly: ids up to 61 are one character, up to 3843 are two, up to 238327 are three. Submitting a URL that already exists returns the existing code instead of minting a new one.

**Redirects count clicks without losing any.** Each redirect inserts a `click` row for history and bumps the denormalized `click_count` on the link with one SQL statement:

```python
update(Link).where(Link.id == link.id).values(click_count=Link.click_count + 1)
```

The database serializes the increment, so 100 concurrent redirects produce a count of exactly 100. A read-modify-write in Python would lose updates under the same load. The test suite fires 100 redirects at once and asserts both the counter and the number of click rows.

**Two database URLs.** The app runs on `asyncpg` through `DATABASE_URL`. Alembic runs migrations over `psycopg2` through `DATABASE_SYNC_URL`. The container's start script applies migrations before the server comes up, so the schema and the code in the image always match.

**Admin surfaces.** A JSON API under `/api/admin` is protected by an `X-Admin-Key` header compared in constant time. A browser dashboard from sqladmin is mounted at `/admin` behind a session login. sqladmin mounts as a Starlette sub-application and intercepts `/admin/*` before FastAPI routing runs, which is why the JSON API lives under a different prefix.

**Behind a proxy.** `ProxyHeadersMiddleware` reads `X-Forwarded-Proto` so generated short links use `https://` and the admin session cookie is marked secure in production.

## API

| Method | Path | Auth | Returns |
|---|---|---|---|
| `GET` | `/` | none | the form |
| `POST` | `/links/` (form field `original_url`) | none | result page with the short link, `422` on an invalid URL |
| `GET` | `/{shortcode}` | none | `302` to the original URL, `404` page if unknown |
| `GET` | `/api/admin/links` | `X-Admin-Key` | every link with its click count |
| `GET` | `/api/admin/links/{shortcode}/analytics/` | `X-Admin-Key` | click rows for the link, `404` if unknown |
| `DELETE` | `/api/admin/links/{id}` | `X-Admin-Key` | deletes the link and its clicks, `404` if unknown |
| `GET` | `/admin` | session login | sqladmin dashboard |

## Schema

```
link                                   click
  id            serial primary key       id          serial primary key
  original_url  varchar not null         link_id     integer references link(id)
  short_code    varchar unique           created_at  timestamptz
  click_count   integer not null default 0
  created_at    timestamptz
```

`short_code` is nullable because the row has to exist before its code can be derived from the id. Clicks are deleted with their link through the ORM cascade.

## Running it

### Docker

```bash
SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))") ADMIN_PASSWORD=pick-one docker compose up --build
```

Postgres 16 with a volume, the app on port 8000, migrations applied at start. Open `http://localhost:8000`.

### Locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env     # set DATABASE_URL, DATABASE_SYNC_URL, SECRET_KEY, ADMIN_PASSWORD
alembic upgrade head
fastapi dev app/main.py
```

### Environment

| Variable | Used by |
|---|---|
| `DATABASE_URL` | the app, `postgresql+asyncpg://...` |
| `DATABASE_SYNC_URL` | Alembic, `postgresql+psycopg2://...` |
| `SECRET_KEY` | session cookie signing and the admin API header |
| `ADMIN_PASSWORD` | the `/admin` dashboard login (username `admin`) |
| `TEST_DATABASE_URL` | tests only, a Postgres database the suite may drop tables in |

## Tests

```bash
TEST_DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/snip_test pytest
```

The suite runs against a real PostgreSQL database, not SQLite, because the behavior under test (the atomic counter, `TRUNCATE ... RESTART IDENTITY`, cascade deletes, constraint timing) is database behavior. Tables are created once per session and truncated after every test so ids, and therefore short codes, are predictable.

Covered: base62 round trips and code lengths, create and redirect, duplicate URL reuse, invalid URL rejection, 404 paths for unknown codes and ids, admin header enforcement (missing, wrong, right), click recording, cascade delete, and the 100-way concurrent redirect check.

CI runs the suite against a Postgres 16 service, applies and reverts the migrations on an empty database, and builds the Docker image.

## Layout

```
app/
  main.py            app, middleware, sqladmin views and auth backend
  database.py        async engine and session dependency
  models.py          Link, Click
  schemas.py         request and response models
  routers/links.py   create and redirect
  routers/admin.py   JSON admin API
  utils/shortener.py base62 encode and decode
  utils/auth.py      X-Admin-Key dependency
  templates/         layout, the form, the result, not found
  static/styles.css  every colour, font, size and space in :root, dark via prefers-color-scheme
migrations/          Alembic
tests/
```

## Frontend

Three server-rendered pages and one stylesheet. Every colour, font, size and space is a custom property in `:root`; a `prefers-color-scheme: dark` block redefines the same names, so no rule has a dark variant of its own. Headings are Newsreader, text is Schibsted Grotesk, the short link is monospace. The page divides with hairlines, not boxes, and the only script is the copy button. Every response carries `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` and `Permissions-Policy`, and `Strict-Transport-Security` when served over HTTPS.

## Limitations

- No expiry, custom aliases, or per-user ownership. Links are public and permanent until an admin deletes them.
- The duplicate check is a lookup, not a unique constraint, so two simultaneous submissions of a brand new URL can create two codes for it.
- One admin credential. Fine for a single operator, not for a team.

## License

MIT
