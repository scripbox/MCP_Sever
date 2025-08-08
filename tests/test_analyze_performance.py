import pytest
from main import app
from httpx import AsyncClient, ASGITransport

@pytest.mark.asyncio
async def test_analyze_performance_default():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/analyze_performance", json={"time_period": "1year"})
        assert response.status_code == 200

@pytest.mark.asyncio
async def test_analyze_performance_with_ids():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {"fund_ids": ["00000000-0000-0000-0000-000000000000"], "time_period": "3year"}
        response = await ac.post("/analyze_performance", json=payload)
        assert response.status_code == 200
