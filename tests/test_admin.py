import re
import pytest

from app.utils import decode_shortcode


def short_code_from(response) -> str:
    return re.search(r"http://test/([0-9A-Za-z]+)", response.text).group(1)


@pytest.mark.asyncio
async def test_admin_routes_require_the_admin_key(raw_client, monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "right-key")
    missing = await raw_client.get("/api/admin/links")
    wrong = await raw_client.get("/api/admin/links", headers={"X-Admin-Key": "wrong-key"})
    right = await raw_client.get("/api/admin/links", headers={"X-Admin-Key": "right-key"})
    assert missing.status_code == 422
    assert wrong.status_code == 403
    assert right.status_code == 200


@pytest.mark.asyncio
async def test_admin_lists_links_with_their_fields(client):
    await client.post("/links/", data={"original_url": "https://example.com"})
    body = (await client.get("/api/admin/links")).json()
    assert len(body["links"]) == 1
    link = body["links"][0]
    assert set(link) == {"id", "original_url", "short_code", "click_count", "created_at"}


@pytest.mark.asyncio
async def test_analytics_for_unknown_code_is_404(client):
    response = await client.get("/api/admin/links/zzzz/analytics/")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_link_removes_it_and_its_clicks(client):
    created = await client.post("/links/", data={"original_url": "https://businessdashboard.shop"})
    code = short_code_from(created)
    await client.get(f"/{code}", follow_redirects=False)

    response = await client.delete(f"/api/admin/links/{decode_shortcode(code)}")
    assert response.status_code == 200

    assert (await client.get(f"/{code}", follow_redirects=False)).status_code == 404
    assert (await client.get("/api/admin/links")).json()["links"] == []


@pytest.mark.asyncio
async def test_delete_unknown_link_is_404(client):
    response = await client.delete("/api/admin/links/9999")
    assert response.status_code == 404
