import pytest
from main import app
from httpx import AsyncClient, ASGITransport

@pytest.mark.asyncio
async def test_correlate_performance_default():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {"time_periods": ["1year", "3year"]}
        response = await ac.post("/correlate_performance", json=payload)
        assert response.status_code == 200
