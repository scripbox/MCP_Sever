import pytest
from main import app
from httpx import AsyncClient, ASGITransport

@pytest.mark.asyncio
async def test_postgres_query_valid_select():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {"query": "SELECT * FROM finances_fund LIMIT 1", "limit": 1}
        response = await ac.post("/postgres_query", json=payload)
        assert response.status_code == 200

@pytest.mark.asyncio
async def test_postgres_query_invalid_statement():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {"query": "DROP TABLE finances_fund"}
        response = await ac.post("/postgres_query", json=payload)
        assert response.status_code == 200
