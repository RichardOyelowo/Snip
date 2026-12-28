import re
import pytest


def short_code_from(response) -> str:
    return re.search(r"http://test/([0-9A-Za-z]+)", response.text).group(1)


@pytest.mark.asyncio
async def test_create_link_returns_short_url(client):
    response = await client.post("/links/", data={"original_url": "https://example.com"})
    assert response.status_code == 200
    assert "http://test/" in response.text


@pytest.mark.asyncio
async def test_short_code_is_base62_of_the_row_id(client):
    first = await client.post("/links/", data={"original_url": "https://a.example"})
    second = await client.post("/links/", data={"original_url": "https://b.example"})
    assert short_code_from(first) == "1"
    assert short_code_from(second) == "2"


@pytest.mark.asyncio
async def test_redirect_to_original_url(client):
    response = await client.post("/links/", data={"original_url": "https://devbrain.online"})
    code = short_code_from(response)
    info = await client.get(f"/{code}", follow_redirects=False)
    assert info.status_code == 302
    assert info.headers["location"] == "https://devbrain.online/"


@pytest.mark.asyncio
async def test_unknown_code_renders_not_found_page(client):
    response = await client.get("/unexisting-ke_ywork", follow_redirects=False)
    assert response.status_code == 404
    assert "<html" in response.text.lower()


@pytest.mark.asyncio
async def test_same_url_twice_returns_the_same_short_link(client):
    first = await client.post("/links/", data={"original_url": "https://businessdashboard.shop"})
    second = await client.post("/links/", data={"original_url": "https://businessdashboard.shop"})
    assert first.status_code == second.status_code == 200
    assert short_code_from(first) == short_code_from(second)


@pytest.mark.asyncio
async def test_invalid_url_is_rejected(client):
    response = await client.post("/links/", data={"original_url": "not a url"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_each_redirect_records_a_click(client):
    response = await client.post("/links/", data={"original_url": "https://example.com"})
    code = short_code_from(response)
    for _ in range(3):
        await client.get(f"/{code}", follow_redirects=False)

    links = (await client.get("/api/admin/links")).json()["links"]
    assert links[0]["click_count"] == 3

    clicks = (await client.get(f"/api/admin/links/{code}/analytics/")).json()["analytics"]
    assert len(clicks) == 3
    assert all(c["link_id"] == links[0]["id"] for c in clicks)
