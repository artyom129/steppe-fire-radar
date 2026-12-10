from datetime import UTC, datetime, timedelta

import pytest

from steppe_fire_radar.firms import Hotspot
from steppe_fire_radar.places import Atlas

NOW = datetime(2026, 8, 21, 12, 0, tzinfo=UTC)


@pytest.fixture(scope="session")
def atlas() -> Atlas:
    return Atlas()


def spot(lat, lon, minutes_ago=60, conf="nominal", frp=10.0, sat="N20", now=NOW) -> Hotspot:
    return Hotspot(lat, lon, now - timedelta(minutes=minutes_ago), sat, conf, frp, "D")
