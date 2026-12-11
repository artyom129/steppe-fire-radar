<div align="center">

# Steppe Fire Radar

**Where the steppe is burning in Kazakhstan, where the fire goes next, and which villages it reaches within three hours.**

[![version](https://img.shields.io/badge/version-2.0.0-b3161b)](#whats-new)
[![CI](https://github.com/artyom129/steppe-fire-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/artyom129/steppe-fire-radar/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.12%20%7C%203.13%20%7C%203.14-24301f)
![tests](https://img.shields.io/badge/tests-55%20passed-56614e)
[![license](https://img.shields.io/badge/license-MIT-e2e5d7)](LICENSE)

**English** · [Русский](README.ru.md) · [Қазақша](README.kk.md)

<img src="docs/screenshots/fire.png" alt="A steppe fire in Abay region with its 1, 2 and 3 hour spread zones and the villages inside them" width="100%">

</div>

Every summer and autumn grass fires run across the Kazakh steppe. On open ground a head fire can move at up to 10 m/s in strong wind, and August and September are the worst months. The state has satellite monitoring, but it goes to emergency services. A farmer or a village has no public map that says *the fire is 20 km away and will be at your fence by 18:50*.

Steppe Fire Radar is that map. It takes NASA satellite hotspots, groups them into fires, pulls the wind, temperature and humidity at each fire, and runs a published grassland fire model forward three hours. Every village inside the forecast zone gets an arrival time, and anyone who subscribed to it in Telegram gets a message.

<a id="whats-new"></a>
## What's new

<details open>
<summary><b>v2.0</b>, 15 December 2026: alerts in Telegram</summary>

- Telegram bot in Kazakh, Russian and English: type a village name or send your location, up to 10 places per person
- A message when a place enters the +1, +2 or +3 hour zone or fire comes within 10 km, with the arrival time, where the fire is, where it is heading and a link to it on the map
- One message per fire and level: a new one only if the danger grows
- A place added while fire is already heading there gets a warning straight away
- `/status` for fires within 50 km, `/demo` for a sample alert, `/stop` deletes everything the bot stored
- On the site: “Check my location” answers from the browser's location; a link to the bot when one is configured
- New endpoint `GET /api/check?lat=&lon=` for any point

</details>

<details>
<summary><b>v1.0</b>, 15 December 2026: first release</summary>

- Live hotspots from VIIRS on NOAA-20 and NOAA-21, refreshed every 15 minutes, no API key needed
- Hotspots grouped into fires; gas flares and plants that glow on several days are labelled industrial and get no forecast
- Hourly weather from Open-Meteo at each fire, aligned to the satellite pass
- Spread zones for +1, +2 and +3 hours from the CSIRO grassland model, shaped as an ellipse along the wind
- 13 379 settlements and all 20 current regions (including Abay, Jetisu and Ulytau, created in 2022)
- Villages sorted by arrival time; snow cover stops the forecast
- Interface in Kazakh, Russian and English, works on phones
- A built-in demo scenario for the months when nothing is burning

</details>

## How it works

```mermaid
flowchart LR
    F["NASA FIRMS<br/>VIIRS hotspots"] --> C["Group into fires<br/>1.5 km, 24 h"]
    H["7 days of hotspots"] --> I{"Hot on 3+ days?"}
    C --> I
    I -- yes --> X["Industrial, no forecast"]
    I -- no --> W["Open-Meteo<br/>wind, temp, RH, snow"]
    W --> M["CSIRO grassland model<br/>rate of spread per hour"]
    M --> Z["Ellipse zones<br/>+1 h, +2 h, +3 h"]
    G["GeoNames + OSM<br/>13 379 settlements, 20 regions"] --> V
    Z --> V["Villages in each zone<br/>with arrival time"]
    V --> UI["Map and API"]
    V --> TG["Telegram alerts"]
```

**The fire model.** Head fire speed comes from Cheney, Gould and Catchpole (1998), *Prediction of fire spread in grasslands*, for natural undisturbed pasture: a power function of the 10 m wind above 5 km/h, a linear one below it. Dead grass moisture follows McArthur (1966) from temperature and humidity; grass dryness (curing) uses the Cruz et al. (2015) function. The fire shape is an ellipse whose length-to-breadth ratio grows with wind (Taylor 1997), with the ignition point at the rear focus. Each hour uses that hour's weather, and the zone is grown from the whole fire front, not just its centre.

**Curing by month.** Last season's dead grass stays fully cured through winter and the spring fire season, green-up lowers it in May and June, and by August the steppe is dry again. Snow deeper than 2 cm stops spread.

## Telegram alerts

The bot speaks to the Bot API directly (long polling, no framework) and runs inside the same process as the map. A real message from `/demo`:

> 🟡 Fire may reach “Raz”yezd Nomer Dvadtsat’ Dva” by 18:50 (3 h after the satellite pass).
>
> Fire in Abay Region: 38 hotspots, 22.7 km to the south-west of you. It is moving north-east at about 9.2 km/h.
>
> Map: …/?fire=bdb2630b66&source=demo&lang=en
> If you see fire or smoke, call 112.

To run your own: create a bot with [@BotFather](https://t.me/BotFather), then start the server with `SFR_TELEGRAM_TOKEN` and `SFR_TELEGRAM_BOT` set. The bot keeps only chat id, language and the places a person added; `/stop` erases them, and a person who blocks the bot is forgotten on the next alert.

## Gallery

<table>
<tr>
<td><img src="docs/screenshots/overview.png" alt="Country view with three fires and the list of villages at risk"></td>
<td><img src="docs/screenshots/fire-kk.png" alt="The same fire with the interface in Kazakh"></td>
</tr>
<tr>
<td colspan="2"><img src="docs/screenshots/check-me.png" alt="Check my location: fire may reach you by 17:50"></td>
</tr>
</table>

<p align="center"><img src="docs/screenshots/phone.png" alt="Phone layout" width="220"></p>

## Run it

```bash
git clone https://github.com/artyom129/steppe-fire-radar.git
cd steppe-fire-radar
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m steppe_fire_radar serve                   # http://127.0.0.1:8000
```

Open `/?source=demo` to see the August demo, or `/?source=demo&lang=kk` for the Kazakh interface. A one-off analysis as JSON:

```bash
python -m steppe_fire_radar snapshot          # live
python -m steppe_fire_radar snapshot --demo
```

| Variable | Default | What it does |
|---|---|---|
| `SFR_FIRMS_MAP_KEY` | empty | A free [FIRMS map key](https://firms.modaps.eosdis.nasa.gov/api/area/). With it the radar asks only for Kazakhstan's bounding box, which is far faster than the regional files |
| `SFR_REFRESH_MINUTES` | `15` | How often live data is refreshed |
| `SFR_DB` | `radar.db` | SQLite file for the last 96 snapshots |
| `SFR_LIVE` | `1` | `0` turns off live downloads (demo only) |
| `SFR_TELEGRAM_TOKEN` | empty | Bot token from @BotFather; turns the bot on |
| `SFR_TELEGRAM_BOT` | empty | The bot's username, for the link on the site |
| `SFR_PUBLIC_URL` | `http://127.0.0.1:8000` | Address used in map links inside alerts |

## API

| Endpoint | Returns |
|---|---|
| `GET /api/snapshot?source=live\|demo` | Fires, hotspots, hourly weather, spread zones and villages at risk |
| `GET /api/fires/{id}` | One fire |
| `GET /api/check?lat=&lon=` | Wildfires within 50 km of a point, the most dangerous first, with arrival time if the point is in a zone |
| `GET /api/config` | Version and the bot's username |
| `GET /api/regions` | The 20 regions as GeoJSON |
| `GET /api/border` | Kazakhstan's border |
| `GET /api/health` | Version and the time of the last live download |

## Data

| Source | Used for | License |
|---|---|---|
| [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/) VIIRS NOAA-20, NOAA-21 | Hotspots, 375 m pixels | NASA open data |
| [Open-Meteo](https://open-meteo.com/) | Hourly wind, temperature, humidity, snow depth | CC BY 4.0 |
| [GeoNames](https://www.geonames.org/) | Settlements with Kazakh and Russian names | CC BY 4.0 |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Border, regions, basemap | ODbL |

`tools/build_data.py` rebuilds the bundled settlements and regions from these sources.

## Limits

The radar is an estimate. Satellites pass a few times a day and FIRMS publishes with a delay of about three hours, so a small fire or one under cloud can be missed, and the zones are counted from the last pass, not from now. The fire model was fitted on Australian grassland, which burns much like the Kazakh steppe but not exactly. Roads, rivers and ploughed strips that stop a fire are not in the model yet. It does not replace emergency services: if you see fire, call 112.

## Roadmap

One release a day:

- ~~Telegram alerts~~ done in v2.0
- **v2.1** Replay of the 2023 Abay region fire: how many hours of warning the radar would have given
- **v2.2** Better spread: land cover, fire breaks, satellite greenness instead of curing by month
- **v2.3** Season statistics and a time-lapse on the map
- **v2.4** Installable web app with offline map
- **v2.5** Public deployment and open API

## Author

[Koncha Artyom](https://github.com/artyom129). MIT license.
