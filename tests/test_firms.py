import httpx2 as httpx

from steppe_fire_radar import firms

VIIRS = """latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,satellite,confidence,version,bright_ti5,frp,daynight
47.8,80.1,330.1,0.4,0.4,2026-08-21,0840,N20,n,2.0NRT,295.1,12.5,D
47.81,80.11,331.0,0.4,0.4,2026-08-21,840,N20,h,2.0NRT,295.1,8.0,D
47.82,80.12,331.0,0.4,0.4,2026-08-21,0840,N20,l,2.0NRT,295.1,1.0,D
10.0,35.0,331.0,0.4,0.4,2026-08-21,0840,N20,n,2.0NRT,295.1,8.0,D
bad,row,,,,,,,,,,,
"""

MODIS = """latitude,longitude,brightness,scan,track,acq_date,acq_time,satellite,confidence,version,bright_t31,frp,daynight
50.0,60.0,310,1,1,2026-08-21,0500,T,85,6.1NRT,290,30.0,D
50.1,60.1,310,1,1,2026-08-21,0500,T,20,6.1NRT,290,30.0,D
"""


def test_parse_viirs_filters_bbox_and_maps_confidence():
    spots = firms.parse_csv(VIIRS)
    assert [s.confidence for s in spots] == ["nominal", "high", "low"]
    assert spots[1].acquired.hour == 8 and spots[1].acquired.minute == 40
    assert spots[0].frp == 12.5


def test_parse_modis_numeric_confidence():
    assert [s.confidence for s in firms.parse_csv(MODIS)] == ["high", "low"]


def test_source_urls_with_and_without_key():
    plain = firms.source_urls("48h")
    assert plain["N20"].endswith("J1_VIIRS_C2_Russia_Asia_48h.csv")
    keyed = firms.source_urls("7d", "abc")
    assert keyed["N21"].endswith("/abc/VIIRS_NOAA21_NRT/46.4,40.4,87.4,55.5/5")


def _client(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_fetch_dedupes_and_reports_failures():
    def handler(request):
        if "J2_" in request.url.path:
            return httpx.Response(503)
        return httpx.Response(200, text=VIIRS)

    with _client(handler) as c:
        spots, errors = firms.fetch(c, "48h")
    assert len(spots) == 3
    assert errors == ["N21: HTTPStatusError"]


def test_fetch_reports_bad_map_key_message():
    with _client(lambda r: httpx.Response(200, text="Invalid MAP_KEY.")) as c:
        spots, errors = firms.fetch(c, "48h", "wrong")
    assert spots == []
    assert errors[0] == "N20: Invalid MAP_KEY."


def test_header_only_file_is_not_an_error():
    header = VIIRS.splitlines()[0] + "\n"
    with _client(lambda r: httpx.Response(200, text=header)) as c:
        spots, errors = firms.fetch(c)
    assert spots == [] and errors == []
