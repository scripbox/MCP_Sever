import pytest
from main import app
from httpx import AsyncClient, ASGITransport

@pytest.mark.asyncio
async def test_sector_analysis_group_by_asset_class():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {"group_by": "asset_class", "aggregation": "count", "limit": 5}
        response = await ac.post("/sector_analysis", json=payload)
        assert response.status_code == 200
