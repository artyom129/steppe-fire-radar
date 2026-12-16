from steppe_fire_radar import landcover as lc


def test_bundled_grid_knows_kazakhstan():
    g = lc.default()
    assert g is not None and g.per_deg == 250
    cover = {
        name: lc.COVER[g.cover_at(*p)]
        for name, p in {
            "Semey pine forest": (50.55, 80.85),
            "Lake Balkhash": (46.5, 75.0),
            "Astana": (51.13, 71.43),
            "Kostanay fields": (53.5, 63.8),
            "Caspian Sea": (45.0, 51.0),
            "Russia, far from the border": (57.5, 60.0),
        }.items()
    }
    assert cover == {
        "Semey pine forest": "forest",
        "Lake Balkhash": "water",
        "Astana": "built",
        "Kostanay fields": "crop",
        "Caspian Sea": "water",
        "Russia, far from the border": "unknown",
    }


def test_window_pads_outside_the_grid():
    g = lc.default()
    w = g.window(55.5, 86.0, 56.5, 89.0)  # runs past the north and east edges
    assert w.shape == (250, 750)
    assert w.cover[:120].max() == 0  # north of 56 N: not bundled
    lat, lon = w.lat_centers()[0], w.lon_centers()[0]
    assert w.index(lat, lon) == (0, 0)
