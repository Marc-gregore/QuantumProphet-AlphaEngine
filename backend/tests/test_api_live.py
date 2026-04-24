import asyncio

import httpx
from httpx import ASGITransport


async def _aget_json(app, path: str):
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get(path)
        return r.status_code, r.json()


def test_live_endpoint_shape():
    from main import app

    status, data = asyncio.run(_aget_json(app, "/api/live"))
    assert status == 200
    assert "live_matches" in data
    assert "live_updated_at" in data
    assert isinstance(data["live_matches"], list)
    assert isinstance(data["live_updated_at"], str)
