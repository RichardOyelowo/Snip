import re
import asyncio

import pytest


@pytest.mark.asyncio
async def test_concurrent_redirects_never_lose_a_click(client):
    """100 redirects at once must all succeed and the counter must read exactly 100.

    The counter is bumped with UPDATE ... SET click_count = click_count + 1,
    which the database serializes. A read-modify-write in Python would lose
    updates here.
    """
    response = await client.post("/links/", data={"original_url": "https://example.com"})
    code = re.search(r"http://test/([0-9A-Za-z]+)", response.text).group(1)

    results = await asyncio.gather(
        *(client.get(f"/{code}", follow_redirects=False) for _ in range(100))
    )
    assert all(r.status_code == 302 for r in results)

    link = (await client.get("/api/admin/links")).json()["links"][0]
    assert link["click_count"] == 100

    clicks = (await client.get(f"/api/admin/links/{code}/analytics/")).json()["analytics"]
    assert len(clicks) == 100
