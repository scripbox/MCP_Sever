import pytest
from main import app
from httpx import AsyncClient, ASGITransport

@pytest.mark.asyncio
async def test_search_funds_minimal():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/search_funds", json={"limit": 5})
        assert response.status_code == 200

@pytest.mark.asyncio
async def test_search_funds_with_filter():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/search_funds", json={"fund_name": "fund", "limit": 5})
        assert response.status_code == 200
