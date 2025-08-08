import pytest
from main import app
from httpx import AsyncClient, ASGITransport

@pytest.mark.asyncio
async def test_nav_trend_analysis_default():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/nav_trend_analysis", json={})
        assert response.status_code == 200
