import asyncio

import httpx
from httpx import ASGITransport


async def _aget_json(app, path: str):
    transport = ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        r = await client.get(path)
        return r.status_code, r.json()


def test_matches_endpoint_shape():
    from main import app

    status, data = asyncio.run(_aget_json(app, "/api/matches"))
    assert status == 200
    assert "matches" in data
    assert "progress" in data
    assert isinstance(data["matches"], list)
    assert isinstance(data["progress"], dict)


def test_meta_calibration():
    from main import app

    status, j = asyncio.run(_aget_json(app, "/api/meta/calibration"))
    assert status == 200
    assert "pickle_exists" in j
    assert "optional_calibrator_pickle" in j
