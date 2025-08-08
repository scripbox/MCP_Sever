import pytest
from main import app
from httpx import AsyncClient, ASGITransport

@pytest.mark.asyncio
async def test_risk_return_scatter_default():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {
            "return_period": "return_3year",
            "risk_column": "fund_recommendation_rating"
        }
        response = await ac.post("/risk_return_scatter", json=payload)
        assert response.status_code == 200
