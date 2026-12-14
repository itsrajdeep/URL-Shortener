import sys
import uuid
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

import pytest
from fastapi.testclient import TestClient

import main

client = TestClient(main.app, follow_redirects=False)


@pytest.fixture
def tracked_url():
    """Create a temporary URL in PostgreSQL and clean it up after the test."""
    code = "s" + uuid.uuid4().hex[:8]
    original_url = f"https://example.com/{code}"

    with main.conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO urls (short_code, original_url, expires_at)
            VALUES (%s, %s, NULL)
            """,
            (code, original_url),
        )
    main.conn.commit()

    yield code, original_url

    with main.conn.cursor() as cur:
        cur.execute("DELETE FROM clicks WHERE short_code = %s", (code,))
        cur.execute("DELETE FROM urls WHERE short_code = %s", (code,))
    main.conn.commit()
    main.r.delete(code)


def test_stats_code_returns_daily_clicks(tracked_url):
    code, _ = tracked_url

    for _ in range(2):
        redirect_resp = client.get(f"/{code}")
        assert redirect_resp.status_code == 302

    response = client.get(f"/stats/{code}")
    assert response.status_code == 200

    data = response.json()
    assert len(data) == 1
    assert "date" in data[0]
    assert data[0]["clicks"] == 2


def test_stats_code_unknown_returns_404():
    code = "missing" + uuid.uuid4().hex[:3]
    response = client.get(f"/stats/{code}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Short URL not found"


def test_stats_top_returns_ordered_top_urls(tracked_url):
    code, _ = tracked_url
    redirect_resp = client.get(f"/{code}")
    assert redirect_resp.status_code == 302

    response = client.get("/stats/top")
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)
    assert 1 <= len(data) <= 10

    for item in data:
        assert "short_code" in item
        assert "original_url" in item
        assert isinstance(item["total_clicks"], int)
        assert item["total_clicks"] >= 1

    counts = [item["total_clicks"] for item in data]
    assert counts == sorted(counts, reverse=True)
