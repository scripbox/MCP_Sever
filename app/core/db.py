import asyncpg
from app.core.config import settings

pool = None

async def init_db_pool():
    global pool
    pool = await asyncpg.create_pool(
        user=settings.POSTGRES_USER,
        password=settings.POSTGRES_PASSWORD,
        database=settings.POSTGRES_DATABASE,
        host=settings.POSTGRES_HOST,
        port=settings.POSTGRES_PORT,
        ssl=settings.POSTGRES_SSL_MODE != "disable",
        min_size=1,
        max_size=settings.CONNECTION_POOL_SIZE,
    )
    return pool

async def get_pool():
    return pool
