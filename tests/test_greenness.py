import math
from datetime import UTC, datetime

import httpx2 as httpx
import numpy as np
import pytest

from steppe_fire_radar import greenness
from steppe_fire_radar.greenness import (
    EARTH_SINUSOIDAL_M,
    GreennessGrid,
    LiveGreenness,
    curing_from_greenness,
    fetch_curing,
    relative_greenness,
)


def test_relative_greenness_and_curing():
    assert relative_greenness(0.5, 0.2, 0.6) == pytest.approx(0.75)
    assert relative_greenness(0.1, 0.2, 0.6) == 0.0  # below the seasonal minimum
    assert relative_greenness(0.5, 0.48, 0.5) is None  # no seasonal signal
    assert relative_greenness(float("nan"), 0.2, 0.6) is None
    assert curing_from_greenness(0.0) == 100.0
    assert curing_from_greenness(0.75) == 25.0
    assert curing_from_greenness(1.0) == 20.0  # floor of the CSIRO curing function


def _grid(lat=50.55, lon=80.85):
    x = EARTH_SINUSOIDAL_M * math.radians(lon) * math.cos(math.radians(lat))
    y = EARTH_SINUSOIDAL_M * math.radians(lat)
    cell = 1000.0
    rows = cols = 5
    return {
        "xll": x - 2.5 * cell,
        "yll": y - 2.5 * cell,
        "cell_m": cell,
        "block": 4,
        "pixel_rows": rows * 4,
        "min": [[0.2] * cols for _ in range(rows)],
        "max": [[0.6] * cols for _ in range(rows)],
        "composites": [
            {"date": "2023-05-09", "published": "2023-05-26", "ndvi": [[0.3] * cols for _ in range(rows)]},
            {"date": "2023-05-25", "published": "2023-06-13", "ndvi": [[0.55] * cols for _ in range(rows)]},
        ],
    }


def test_grid_uses_only_published_images():
    g = GreennessGrid(_grid())
    before = g.curing_at(50.55, 80.85, datetime(2023, 6, 8, tzinfo=UTC))
    assert before == (75.0, "2023-05-09")
    after = g.curing_at(50.55, 80.85, datetime(2023, 6, 14, tzinfo=UTC))
    assert after == (20.0, "2023-05-25")  # RG 0.875 gives 12.5 %, raised to the 20 % floor
    assert g.curing_at(50.55, 80.85, datetime(2023, 5, 1, tzinfo=UTC)) is None  # nothing published yet
    assert g.curing_at(52.0, 80.85, datetime(2023, 6, 8, tzinfo=UTC)) is None  # outside the grid


def test_curing_field_matches_point_lookup():
    g = GreennessGrid(_grid())
    when = datetime(2023, 6, 8, tzinfo=UTC)
    field = g.curing_field(np.array([50.55, 52.0]), np.array([80.85, 80.9]), when)
    assert field[0, 0] == g.curing_at(50.55, 80.85, when)[0]
    assert np.isnan(field[1]).all()  # outside the grid
    assert g.curing_field(np.array([50.55]), np.array([80.85]), datetime(2023, 5, 1, tzinfo=UTC)) is None


def test_bundled_replay_grid_covers_the_fire():
    path = greenness.Path(__file__).resolve().parents[1] / "data" / "replay" / "abay-2023" / "greenness.json.gz"
    g = GreennessGrid.load(path)
    value = g.curing_at(50.56, 80.63, datetime(2023, 6, 8, 8, tzinfo=UTC))
    assert value is not None
    curing, image = value
    assert 20 <= curing <= 100
    assert image == "2023-05-09"  # the 25 May composite was published only on 13 June


def _ornl(request: httpx.Request) -> httpx.Response:
    start = request.url.params["startDate"]
    year = int(start[1:5])
    if year < 2023:
        value = 2000 if year % 2 else 6000  # seasons alternate between 0.2 and 0.6
        subset = [{"calendar_date": f"{year}-06-10", "proc_date": f"{year}180000000", "data": [value, value]}]
    else:
        subset = [
            {"calendar_date": "2023-05-09", "proc_date": "2023146133414", "data": [3000, 3000]},
            {"calendar_date": "2023-05-25", "proc_date": "2023164004240", "data": [9000, 9000]},
        ]
    return httpx.Response(200, json={"subset": subset})


def test_fetch_curing_from_service():
    with httpx.Client(transport=httpx.MockTransport(_ornl)) as client:
        curing, image = fetch_curing(client, 50.55, 80.85, datetime(2023, 6, 8, tzinfo=UTC))
    assert image == "2023-05-09"  # the later composite was not published yet
    assert curing == 75.0  # NDVI 0.3 between 0.2 and 0.6


def test_live_cache_queue_and_errors(tmp_path):
    calls = []

    class Client:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def fetch(client, lat, lon, when):
        calls.append((lat, lon))
        if len(calls) == 1:
            raise httpx.ConnectError("offline")
        return (88.0, "2023-05-09")

    live = LiveGreenness(str(tmp_path / "g.db"), Client, fetch=fetch)
    when = datetime(2023, 6, 8, tzinfo=UTC)
    assert live.lookup(50.55, 80.85, when) is None  # unknown: queued, calendar used meanwhile
    assert live.lookup(50.53, 80.82, when) is None  # same 0.1 degree cell: not queued twice
    assert live.queue.qsize() == 1
    assert live.work_once(timeout=0) is True  # first attempt fails, nothing cached
    assert live.lookup(50.55, 80.85, when) is None  # queued again
    assert live.work_once(timeout=0) is True
    assert live.lookup(50.55, 80.85, when) == (88.0, "2023-05-09")
    assert live.work_once(timeout=0) is False
