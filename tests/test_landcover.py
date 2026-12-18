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


def test_window_carries_the_breaks_grid():
    import numpy as np

    from steppe_fire_radar.landcover import LandCover

    codes = np.full((10, 10), 30, np.uint8)
    brk = np.zeros((10, 10), np.uint8)
    brk[4, :] = 12
    grid = LandCover(codes, 10, 50.0, 80.0, breaks=brk)
    win = grid.window(49.3, 80.2, 49.8, 80.6)
    assert win.breaks is not None and win.breaks.shape == win.cover.shape
    assert (win.breaks[2] == 12).all() and win.breaks.sum() == 12 * win.shape[1]
    assert LandCover(codes, 10, 50.0, 80.0).window(49.3, 80.2, 49.8, 80.6).breaks is None
