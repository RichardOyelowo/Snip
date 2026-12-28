async def test_every_response_carries_the_security_headers(client):
    response = await client.get("/")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "strict-transport-security" not in response.headers


async def test_unknown_code_is_a_404_page(client):
    response = await client.get("/zzzzzzzz")
    assert response.status_code == 404
    assert "No link at that address" in response.text
