import pytest
from main import app
from httpx import AsyncClient, ASGITransport

@pytest.mark.asyncio
async def test_describe_schema_all():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/describe_schema", json={})
        assert response.status_code == 200

@pytest.mark.asyncio
async def test_describe_schema_specific():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        response = await ac.post("/describe_schema", json={"table_name": "finances_fund"})
        assert response.status_code == 200
