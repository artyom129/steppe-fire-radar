from steppe_fire_radar.places import CURRENT_NAMES


def test_current_regions_include_2022_reform(atlas):
    isos = {f["properties"]["iso"] for f in atlas.regions_geojson["features"]}
    assert len(isos) == 20
    assert {"KZ-10", "KZ-33", "KZ-62"} <= isos  # Abay, Jetisu, Ulytau


def test_region_lookup(atlas):
    assert atlas.region_of(50.42, 80.25)["iso"] == "KZ-10"  # Semey is in Abay region now
    assert atlas.region_of(51.17, 71.43)["iso"] == "KZ-71"  # Astana
    assert atlas.region_of(55.75, 37.6) is None  # Moscow


def test_border(atlas):
    assert atlas.in_kazakhstan(48.0, 67.0)
    assert not atlas.in_kazakhstan(41.3, 69.3)  # Tashkent


def test_settlements_index(atlas):
    assert len(atlas.settlements) > 13000
    found = atlas.settlements_in_bbox(47.9, 80.3, 48.0, 80.5)
    assert any(s.name == "Ayagoz" and s.name_kk == "Аягөз" for s in found)


def test_towns_carry_their_current_names(atlas):
    names = {s.id: (s.name_ru, s.name_kk) for s in atlas.settlements}
    assert set(CURRENT_NAMES) <= set(names)
    assert names["1526273"] == ("Астана", "Астана")
    assert names["1519922"] == ("Кызылорда", "Қызылорда")
    towns = {n for s in atlas.settlements if s.population >= 100_000 for n in (s.name_ru, s.name_kk)}
    assert not towns & {"Алма-Ата", "Ак-Мола", "Ак-Мечеть", "Чимкент", "Вірний", "Акмолінськ"}
