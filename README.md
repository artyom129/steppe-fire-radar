<div align="center">

# Steppe Fire Radar

**Where the steppe is burning in Kazakhstan, where the fire goes next, and which villages it reaches before the next satellite pass.**

[![version](https://img.shields.io/badge/version-6.0.0-b3161b)](#whats-new)
[![CI](https://github.com/artyom129/steppe-fire-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/artyom129/steppe-fire-radar/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.12%20%7C%203.13%20%7C%203.14-24301f)
![tests](https://img.shields.io/badge/tests-135%20passed-56614e)
[![license](https://img.shields.io/badge/license-MIT-e2e5d7)](LICENSE)

**English** · [Русский](README.ru.md) · [Қазақша](README.kk.md)

<img src="docs/screenshots/plan-en.png" alt="A fire in Abay Region: a white 5.6 km strip around Koshkental, the fire goes past the village, the blue line shows the road to leave by" width="100%">

</div>

Every summer and autumn grass fires run across the Kazakh steppe. On open ground a head fire can move at up to 10 m/s in strong wind, and August and September are the worst months. The state has satellite monitoring, but it goes to emergency services. A farmer or a village has no public map that says *the fire is 20 km away and will be at your fence by 18:50*.

Steppe Fire Radar is that map. It takes NASA satellite hotspots, groups them into fires, pulls the wind, temperature and humidity at each fire, and runs a published grassland fire model forward twelve hours, up to the next satellite pass. Every village inside the forecast zone gets an arrival time, and anyone who subscribed to it in Telegram gets a message.

Tap a village at risk and the radar answers two questions: where to plough the shortest strip that holds the fire, and which road to leave by. Each answer comes with a deadline. In the picture above the strip is white and the road is blue. The steps to open this plan in the demo are in [Run it](#run).

<a id="whats-new"></a>
## What's new

<details open>
<summary><b>v6.0</b>, 27 December 2026: where to plough and which way to leave</summary>

- "Start ploughing by 17:25": tap a village at risk and the radar finds the shortest strip that holds the fire. Lakes, rivers and wide roads count as ready-made parts of the shield, so Sergiopol in the demo needs only 550 m
- "Leave by 17:15": the radar names the nearest village clear of the fire, the road number, the last minute to set off, and the detour if one is left
- When another fire burns nearby, the radar counts them together: the road keeps clear of both, and the strip holds every fire that heads for the village
- Pick how many tractors there are: 1, 2, 3 or 5. The strip and the times are worked out again. When there is no time to plough, the radar says so and puts the way out first
- Every plan goes through the fire model before it is shown. The zones on the map are drawn with the strip in place, so you see the fire go around the village
- The strip downloads as a GPX track for the navigator in the cab
- 195,000 km of OpenStreetMap roads are bundled, 1.2 MB. The device works out the plan itself, and the "Save for offline use" button now keeps the roads too, so it works with no signal
- In the tests a second model, the server one, checks the strips: on the ground around five real villages the fire does not get to the houses

</details>

<details>
<summary><b>v5.0</b>, 22 December 2026: works with no signal</summary>

- "What if it burns here?": tap anywhere in Kazakhstan, set the wind, and see where the fire gets in 12 hours, which villages it reaches and when. The fire model runs in the browser, a typical run takes 0.1 to 0.6 s on a desktop, and the zone follows the slider under your finger
- The weather comes from the Open-Meteo forecast hour by hour, or from the sliders. The radar says why when a fire would not spread: snow, damp grass or nothing to burn
- Draw a ploughed strip and see whether it holds. In the example below a 20 m strip cuts the burned area from 763 to 49 km² and saves three of four villages, while a 4 m strip changes nothing
- The radar installs on a phone or a computer. One button saves the ground map, 13,379 villages and the latest data, about 3 MB, and then everything opens without a connection, with the time of the data shown
- A ground map drawn on the device from the bundled grid: forest, steppe, fields, water, towns and roads
- The browser model is checked against the server one cell by cell on five landscapes, to nine digits
- Larger towns carry their current names in Russian and Kazakh; the font and the map library are bundled

<img src="docs/screenshots/whatif.png" alt="A what-if fire near a lake in Kostanay region stopped by a ploughed strip 20 m wide" width="100%">

</details>

<details>
<summary><b>v4.2</b>, 19 December 2026: the whole 2025 season</summary>

- A new "Season" tab: every vegetation fire the satellites saw in Kazakhstan in 2025, from the FIRMS yearly archive of Suomi NPP and NOAA-20 (90,657 hotspots, 860 KB, bundled)
- The panel gives the totals, a bar per month, the five worst days, the eight largest fires with the nearest village, and every region by hotspot area. A click on a day or a fire takes the map there
- A time-lapse on the map: a slider over the 365 days with a strip of the daily hotspot counts. The current day burns white, the last few days orange, and older days stay as a dark scar, so by December the map shows where the steppe burned all year
- Days are counted in Kazakhstan time, and the area is a floor: only cells that held a hotspot count
- `GET /api/season` returns the same numbers and the points, `tools/build_season.py` rebuilds them for any year FIRMS has published

</details>

<details>
<summary><b>v4.1</b>, 18 December 2026: roads and rivers hold the flanks</summary>

- Roads, railways, rivers and canals of all Kazakhstan from OpenStreetMap are in the model: about 150,000 lines, each with the width of bare ground a fire has to cross (7 m for a district road, 15 m for a highway, the tagged width for a river), bundled with the radar (700 KB)
- Whether the fire gets across is decided by the Wilson (1988) firebreak experiments: the chance grows with fireline intensity and falls with the width of the strip, and trees or shrubs next to it make a jump far more likely
- Intensity is taken in the direction the fire moves, so the head of a wind-driven fire still jumps a road while its flanks and back stop at it
- On the 2023 replay: still 3 of 9 villages warned 14.7 hours ahead, false alarms down from 22 to 14

</details>

<details>
<summary><b>v4.0</b>, 16 December 2026: the fire sees the ground</summary>

- A land cover map of all Kazakhstan in every forecast, from ESA WorldCover 2021: about 440 by 290 m per cell, bundled with the radar (2 MB)
- Steppe, shrubs, cropland and reeds burn by the CSIRO grassland model, each at its own pace; forest by the Canadian FBP C-3 pine model or by the grass under the trees, whichever is faster
- Rivers, lakes, towns and snow stop the fire, and a cell that is partly water or built-up burns slower
- Zones are no longer ellipses: the radar computes when the fire reaches each cell, hour by hour with that hour's wind, and draws the 1, 3, 6 and 12 hour lines from it. They bend around lakes and leave towns out
- Grass dryness from MODIS is taken for every cell, not once per fire
- A town counts as threatened when the zone reaches its edge, not its centre point (0.7 km for a village, about 3.6 km for a town of 33,000)
- The fire card says what burns on the way: "steppe 78%, cropland 19%, water 3%"
- On the 2023 replay: 3 of 9 villages warned 14.7 hours ahead with 22 false alarms; the v3.0 ellipse had 2 of 9 with 31

</details>

<details>
<summary><b>v3.0</b>, 15 December 2026: a calmer, plainer interface</summary>

- The panel says things in sentences: "15 villages could be in the fire's path within 12 hours", "38 hotspots, latest image under an hour ago"
- Every village shows one time, the hour the fire may reach it ("by 16:50"), in the colour of its zone
- The fire card shows each zone's time with "in 1 h" beside it, then the fire speed, wind and humidity
- Solid panels and one typeface (Golos Text); colour is kept for the fire zones and threat levels
- The map is a plain dark ground with water, borders and place names, so it reads the same on a slow connection

</details>

<details>
<summary><b>v2.3</b>, 14 December 2026: a new interface</summary>

- A vector map on WebGL (MapLibre GL 6) over the whole screen: it opens as a globe and flies in to Kazakhstan
- A dark map of the steppe at night, close to what a thermal satellite sees: hotspots glow and pulse, the zones run from red to straw
- Place names on the map follow the interface language, Kazakh included
- Floating panels over the map; on a phone the panel is a bottom sheet you drag up and down
- The fire card shows the four zones as cards with their own colour, and the source of grass dryness as a chip
- The 2023 replay plays from a dock at the bottom of the map; space plays and pauses, the arrow keys step through passes
- Buttons, rows and cards answer the pointer; everything holds still under reduced motion

</details>

<details>
<summary><b>v2.2</b>, 13 December 2026: grass dryness from satellite</summary>

- Grass dryness comes from MODIS Terra greenness (MOD13Q1, 250 m, 16-day NDVI): each area's current NDVI against its own range over the past five seasons
- A satellite image is used only after its publication date, so a forecast never sees a picture that did not exist yet
- Live mode fetches the greenness of a 5 by 5 km area around each new fire in the background and keeps it for 16 days; until then the calendar is used, and the fire card says which source it shows
- On the 2023 replay satellite dryness warned 2 of 9 villages 14.7 hours ahead with 27 false alarms, against 0 of 9 with the calendar
- The replay has a third switch position, "By satellite", and it is now the default

</details>

<details>
<summary><b>v2.1</b>, 12 December 2026: tested on a real fire</summary>

- Replay of the June 2023 Semey Ormany fire, pass by pass, from the FIRMS archive and ERA5 weather of those days, with a play button and a slider on the map
- A score that uses only satellite observations: which villages the fire reached, which of them a zone covered earlier, and by how many hours
- Forecast zones now reach +1, +3, +6 and +12 hours: the replay showed that satellites pass about 11 hours apart, so a 3-hour forecast ends long before the next image
- A switch between grass dryness by month and fully dry grass, with all four model variants side by side
- `python -m steppe_fire_radar replay` prints the same table in the terminal
- The replay data is bundled (360 KB); `tools/build_replay.py` rebuilds it by reading only the needed days out of the 5 MB yearly FIRMS files with HTTP range requests

</details>

<details>
<summary><b>v2.0</b>, 11 December 2026: alerts in Telegram</summary>

- Telegram bot in Kazakh, Russian and English: type a village name or send your location, up to 10 places per person
- A message when a place enters a forecast zone or fire comes within 10 km, with the arrival time, where the fire is, where it is heading and a link to it on the map
- One message per fire and level: a new one only if the danger grows
- A place added while fire is already heading there gets a warning straight away
- `/status` for fires within 50 km, `/demo` for a sample alert, `/stop` deletes everything the bot stored
- On the site: "Check my location" answers from the browser's location, and a link to the bot appears when one is configured
- New endpoint `GET /api/check?lat=&lon=` for any point

</details>

<details>
<summary><b>v1.0</b>, 10 December 2026: first release</summary>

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
    N["MODIS NDVI<br/>grass dryness"] --> M
    L["ESA WorldCover, OSM<br/>forest, steppe, fields, water, towns, roads"] --> M
    M --> Z["Arrival time per cell<br/>zones +1, +3, +6, +12 h"]
    G["GeoNames + OSM<br/>13,379 settlements, 20 regions"] --> V
    Z --> V["Villages in each zone<br/>with arrival time"]
    R["OpenStreetMap roads"] --> S["The strip<br/>where to plough, when to start"]
    R --> E["The way out<br/>which road, when to leave"]
    Z --> S
    Z --> E
    S --> UI["Map"]
    E --> UI
    V --> UI
    V --> A["API"]
    V --> TG["Telegram alerts"]
```

Head fire speed comes from Cheney, Gould and Catchpole (1998), *Prediction of fire spread in grasslands*, for natural undisturbed pasture: a power function of the 10 m wind above 5 km/h, a linear one below it. Dead grass moisture follows McArthur (1966) from temperature and humidity; grass dryness (curing) uses the Cruz et al. (2015) function. The fire shape is an ellipse whose length-to-breadth ratio grows with wind (Taylor 1997), with the ignition point at the rear focus. Each hour uses that hour's weather, and the zone grows from the whole fire front.

Since v4.0 the speed differs from cell to cell. Each cell of the bundled land cover grid (ESA WorldCover 2021 at 10 m, folded to 1/250 degree) has a main cover and the share of it that cannot burn. Grass, shrubs and reeds use natural pasture, cropland grazed pasture, sparse vegetation eaten-out pasture. Forest uses the Canadian Forest Fire Behavior Prediction System fuel type C-3 (mature pine, Forestry Canada 1992) with fine fuel moisture from temperature and humidity (Van Wagner 1987), or the grass model if the grass under the trees runs faster. Water, built-up land and snow do not burn. The arrival time of the fire in every cell comes from a shortest-path search over 368 directions (minimum travel time, Finney 2002); a step is blocked if any cell it crosses cannot burn, and the weather is that of the hour the fire leaves the cell.

Since v4.1 roads, railways, rivers and canals from OpenStreetMap stand between cells. They are far narrower than a cell, so each cell keeps the width of the widest bare strip through it. A step that leaves or crosses such a cell has to breach it. The chance comes from Wilson (1988), who burned 113 grass fires up to breaks 1.5 to 15 m wide: per 100 m of fire line it is a logistic function of fireline intensity and break width, with a separate width coefficient when trees or shrubs grow within 20 m. Intensity is Byram's: heat yield times fuel load times the rate of spread in the direction of the step. Over a cell the chance is extended to the cell's length of fire line (Swedosh et al. 2021), and the fire crosses where that chance is one half or more.

Grass dryness (curing) comes from satellite greenness (Burgan and Hartford 1993): the latest MODIS NDVI of the area is placed between that area's season minimum and maximum over the past five years, and dryness is 100 % minus that share. When no satellite value is ready, a month table stands in: last season's dead grass stays fully cured through winter and the spring fire season, green-up lowers it in May and June, and by August the steppe is dry again. Snow deeper than 2 cm stops spread.

Since v5.0 the same model also runs in the browser (`static/spread.js`, in a worker), on the same land cover and fire break grids, which the device downloads once as a 2.8 MB file. `tests/test_browser_model.py` runs both on the same ground and compares the arrival time in every cell. A ploughed strip is a fire break of the chosen width, breached by the same Wilson formula as a road.

### The plan for a village

Since v6.0 the radar looks for a strip and a way out for the village. The browser works out both from the time the fire gets to every cell. Fires within 100 km of the chosen one are counted with it (`static/fires.js`), each with its own weather and satellite pass.

Where to plough (`static/shield.js`):

- Fire goes from cell to cell and has many ways to the village. The shortest strip that crosses all of them is called a minimum cut, and maximum flow finds it exactly (Ford and Fulkerson 1956, Dinic 1970).
- The price of a cut is the length of the strip on the ground times the number of plough passes. The edge weights for that follow Boykov and Kolmogorov (2003).
- Water, buildings and roads that hold this fire on their own cost nothing, and the strip joins them up. The line never crosses water, houses, forest or reeds, where a tractor cannot go.
- Then the line is pulled tight, so the tractor does not follow the steps of the cells.
- The width comes from the Wilson formula, worked out for the head of the fire in the hardest hour still ahead.
- A tractor sets off in half an hour, drives at 8 km/h and takes 3 m per pass. Ground the fire reaches before the work is done, or within half an hour after it, is ruled out.
- When several strips take nearly the same work, up to 30 % apart, the one that can start later wins. When there is no time for any of them, the radar tries short arcs right beside the village.
- The finished plan is run through the fire model. The radar shows it if the village stays clear, and says until what hour the estimate runs.

Which road to leave by (`static/escape.js`):

- The way out is searched on OpenStreetMap roads. A road counts as cut half an hour before the fire gets to its shoulder, even when the road itself would hold the fire.
- A search from the village finds the quickest way to the nearest village more than 5 km from the fire, and the last minute to set off on it.
- A search back from the safe places finds the last minute when any way out is open.
- Speeds are held down for smoke and a line of cars: 60 km/h on highways, 35 on village roads.

`tests/test_plan.py` hands the strips to the server model and compares the cut with a second algorithm on random grids.

## Does it work? The 2023 fire, replayed

On 8 June 2023 a fire started in the Semey Ormany reserve in Abay region. It burned 63,333 ha and 14 people died. The radar replays it from the FIRMS archive: at every satellite pass it sees only the hotspots and weather known at that moment, draws its zones, and is then scored against what the satellites saw later. A village counts as reached when a hotspot appears within 1 km of it.

| Model | Zones | Grass dryness | Warned in advance | Median lead | False alarms |
|---|---|---|---|---|---|
| ellipse (v2.0) | +1/+2/+3 h | by month | 0 of 9 | none | 8 |
| ellipse (v3.0) | +1/+3/+6/+12 h | by satellite | 2 of 9 | 14.7 h | 31 |
| land cover (v4.0) | +1/+3/+6/+12 h | by satellite | 3 of 9 | 14.7 h | 22 |
| land cover and roads | +1/+3/+6/+12 h | by month | 0 of 9 | none | 8 |
| **land cover and roads (v4.1)** | +1/+3/+6/+12 h | **by satellite** | **3 of 9** | **14.7 h** | **14** |
| land cover and roads | +1/+3/+6/+12 h | fully dry | 5 of 9 | 14.7 h | 31 |

The older rows are recomputed with the v4.0 rule that a town is threatened at its edge, so they differ a little from earlier releases (v3.0 had 27 false alarms with the centre-point rule).

<img src="docs/screenshots/replay.png" alt="Replay at 14:34 on 8 June 2023: with satellite dryness the 12-hour zone covers Uspenka, Podnebesnoye and Baryshovka 14.7 hours before the fire arrived" width="100%">

What the replay showed:

- VIIRS images this area in the morning and again about 11 hours later, so the forecast has to reach the next pass. With a 3-hour horizon no village could be warned, whatever the model said.
- At the 14:34 pass the model sent the fire east, and east is where it went. The distance came out short: with June dryness taken from the calendar the zone covered 11 km in 12 hours, while the fire covered about 21 km. In that hot drought (35 °C, 17 % humidity) the forest floor was drier than the calendar assumes.
- The MODIS image of 9 May 2023, the latest one published before the fire, put the area at 90 to 100 % dry; the calendar said 60 %. With that value Uspenka and Baryshovka would have had 14.7 hours of warning, about 11.7 after the FIRMS delay.
- Treating all grass as fully dry warns one more village but more than doubles the false alarms, because the zones also widen around small fires that later burned out. Satellite dryness keeps the warnings and drops most of those.
- For 3 of the 9 villages the first hotspot anywhere near them was already at the village, so no satellite system could have warned them.
- Land cover (v4.0) cut false alarms by a third and added Podnebesnoye to the warned villages. Rivers, the Irtysh floodplain and fields now hold zones back where the ellipse ran straight through.
- Roads and rivers (v4.1) took false alarms from 22 to 14 without losing a warned village. With all grass taken as fully dry the drop is larger, from 71 to 31: a wide zone around a small fire is exactly what a road or a river holds back.
- In the Semey pine forest the Canadian C-3 model alone ran at 1.2 to 1.7 km/h, while the satellites show the front moving about 2.6 km/h by day on 8 June. With C-3 alone the replay warned nobody. The grass under the pines is what carried the fire, so a forest cell takes the faster of the two.
- On the night of 8 to 9 June the fire covered 8.6 km in 51 minutes and reached Uspenka. ERA5 shows a wind of 8 km/h that night: the squall that drove the fire is not in the weather data, and no model fed with it could predict that run.

Nothing in the model was fitted to this fire: the dryness formula and the five-year baseline are general, and the replay uses only images that existed at each moment. Land cover came in v4.0, roads and rivers in v4.1. Ploughed fire strips around villages are not in OpenStreetMap, so the replay does not count them.

## The 2025 season in numbers

The radar's live view shows the last two days. The season view shows the whole of 2025, from the same satellites, after NASA's standard reprocessing.

| | 2025 |
|---|---|
| Fires | 18,888 |
| Area under hotspots | about 9,900 km² (a floor) |
| Large fires, over 10 km² | 65 |
| Days with fire seen | 345 of 365 |
| The worst day | 1 September: 1,727 hotspots, Kostanay and Aktobe regions |
| The largest fire | 59 km², 5 to 6 April, 10.5 km from Zhemeley, Kostanay region |

<img src="docs/screenshots/season.png" alt="The 2025 season on 1 September: the whole year's hotspots as a dark scar over northern Kazakhstan, the day's fires bright in Kostanay and Aktobe regions, a bar per month and the worst days" width="100%">

What the year shows:

- March and April hold half the year: 49 % of hotspots and 51 % of fires. Much of this is likely the burning of last year's grass and stubble before the new growth; a satellite cannot tell a deliberate burn from a wildfire, so the radar counts both.
- The second wave comes in September and October with 24 % of hotspots, after the harvest. Two of the five worst days, 1 and 4 September, burned mostly in Kostanay and Aktobe regions.
- North Kazakhstan and Kostanay regions have the most area under hotspots, about 1,500 km² each. Kyzylorda region had 2,508 fires, more than any region but North Kazakhstan, and not one of them grew past 10 km².
- The area is a floor. Fire that runs across a cell between two passes leaves no hotspot there, so the burned area is larger than these numbers.

## Telegram alerts

The bot speaks to the Bot API directly (long polling, no framework) and runs inside the same process as the map. A real message from `/demo`:

> 🟠 Fire may reach “Raz”yezd Nomer Dvadtsat’ Dva” by 18:50 (3 h after the satellite pass).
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
<td><img src="docs/screenshots/check-me.png" alt="Check my location"></td>
<td><img src="docs/screenshots/fire.png" alt="Fire card with the four zones"></td>
</tr>
<tr>
<td colspan="2"><img src="docs/screenshots/offline.png" alt="No connection: a what-if fire near Temirtau on the ground map stored on the device"></td>
</tr>
</table>

<p align="center"><img src="docs/screenshots/phone.png" alt="Phone layout" width="220"> <img src="docs/screenshots/phone-whatif.png" alt="What if on a phone" width="220"> <img src="docs/screenshots/phone-plan.png" alt="The plan for a village on a phone" width="220"></p>

<a id="run"></a>
## Run it

```bash
git clone https://github.com/artyom129/steppe-fire-radar.git
cd steppe-fire-radar
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m steppe_fire_radar serve                   # http://127.0.0.1:8000
```

How to open the plan for a village:

1. Open <http://127.0.0.1:8000/?lang=en> and press "Demo".
2. Press the fire in Abay Region, on the map or in the "Fires" list.
3. In the "Villages near this fire" list press Koshkental.

The plan opens under the village: start ploughing by 17:25, leave by 17:15. The address `/?source=demo&fire=bdb2630b66&village=12161031&lang=en` opens the same plan at once.

`/?source=demo` opens the August demo, `/?source=whatif&at=52.5,64.2` works out a what-if fire, `/?source=replay` shows the 2023 fire and `/?source=season` the whole 2025 season. The page starts in Russian: add `&lang=en` for English or `&lang=kk` for Kazakh. The replay score in the terminal: `python -m steppe_fire_radar replay`. A one-off analysis as JSON:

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
| `SFR_TELEGRAM_API` | `https://api.telegram.org` | Bot API address, for a self-hosted `telegram-bot-api` server |
| `SFR_REPLAY` | `1` | `0` skips computing the 2023 replay at start-up |
| `SFR_GREENNESS` | `1` | `0` turns off satellite dryness and keeps the month table |
| `SFR_SEASON` | `1` | `0` turns off the season view and skips computing it at start-up |

## API

| Endpoint | Returns |
|---|---|
| `GET /api/snapshot?source=live\|demo` | Fires, hotspots, hourly weather, spread zones and villages at risk |
| `GET /api/fires/{id}` | One fire |
| `GET /api/check?lat=&lon=` | Wildfires within 50 km of a point, the most dangerous first, with arrival time if the point is in a zone |
| `GET /api/config` | Version, the bot's username and the seasons on the server |
| `GET /api/replay` | The 2023 replay: hotspots, every pass with its zones, scores and the model variants |
| `GET /api/season?year=` | One season: totals, months, regions, the worst days, the largest fires, daily counts and every hotspot by day for the time-lapse |
| `GET /api/regions` | The 20 regions as GeoJSON |
| `GET /api/border` | Kazakhstan's border |
| `GET /api/offline/ground` | Land cover and fire breaks of the whole country, one byte per cell each, gzipped; the grid size is in the `X-Grid-*` headers |
| `GET /api/offline/roads` | Road network for the way out: gzip, a JSON header that lists the arrays, then the arrays |
| `GET /api/offline/places` | Every settlement as compact rows |
| `GET /api/health` | Version and the time of the last live download |

## Data

| Source | Used for | License |
|---|---|---|
| [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/) VIIRS NOAA-20, NOAA-21; Suomi NPP in the yearly archive | Hotspots, 375 m pixels | NASA open data |
| [Open-Meteo](https://open-meteo.com/) | Hourly wind, temperature, humidity, snow depth | CC BY 4.0 |
| [MODIS MOD13Q1](https://modis.ornl.gov/) via ORNL DAAC | Greenness for grass dryness, 250 m, 16-day | NASA open data |
| [ESA WorldCover 2021](https://esa-worldcover.org/) v200 | Land cover, 10 m folded to ~440 x 290 m | CC BY 4.0 |
| [GeoNames](https://www.geonames.org/) | Settlements with Kazakh and Russian names | CC BY 4.0 |
| [OpenStreetMap](https://www.openstreetmap.org/copyright) | Border, regions; roads, railways, rivers and canals as fire breaks; the road network for the way out | ODbL |
| [OpenFreeMap](https://openfreemap.org/) | Vector basemap (OpenMapTiles, OpenStreetMap data) | ODbL |

`tools/build_data.py` rebuilds the bundled settlements and regions from these sources, `tools/build_replay.py` the 2023 replay (FIRMS yearly archive and Open-Meteo historical weather), `tools/build_greenness.py` the MODIS greenness of the replay area, `tools/build_landcover.py` the land cover grid (reads the WorldCover tiles' overviews over HTTP; needs `pip install -e ".[build]"`), `tools/build_breaks.py` the fire break grid from Overpass, `tools/build_season.py 2025` the season file from the FIRMS yearly archive, `tools/build_roads.py` the road network from the [Geofabrik](https://download.geofabrik.de/asia/kazakhstan.html) extract (a file of about 230 MB; needs `pip install osmium`).

## Limits

The radar is an estimate. Satellites pass a few times a day and FIRMS publishes with a delay of about three hours, so a small fire or one under cloud can be missed, and the zones are counted from the last pass, not from now. The fire model was fitted on Australian grassland, which burns much like the Kazakh steppe but not exactly. Rivers, lakes, towns, roads and railways now stop or slow the fire, but strips that are already ploughed are not on the map, embers blown across a road are not modelled, and the land cover is from 2021. Road widths are typical values for each class, not measured ones. Forest is modelled as pine; birch stands burn slower than that.

The strip and the way out are worked out on cells of about 440 by 290 m, so the exact line for the plough is chosen on the spot. The forecast runs for 12 hours from the last satellite pass, and the radar does not vouch for the strip beyond that. It does not see real smoke, traffic jams or closed roads. On the map 2,514 of the 13,379 settlements have no road to the rest of the network. Emergency services and local authorities decide on ploughing and evacuation.

The radar does not replace emergency services. If you see fire, call 112.

## Roadmap

One release a day:

- ~~Telegram alerts~~ done in v2.0
- ~~Replay of the 2023 fire~~ done in v2.1
- ~~Grass dryness from satellite~~ done in v2.2
- ~~A new interface~~ done in v2.3 and v3.0
- ~~Land cover, rivers, lakes and towns as fire breaks~~ done in v4.0
- ~~Roads, railways and rivers as fire breaks~~ done in v4.1
- ~~Season statistics and a time-lapse on the map~~ done in v4.2
- ~~Installable web app with offline map~~ done in v5.0, together with the fire model in the browser
- ~~Where to plough a strip and which road to leave by~~ done in v6.0
- **v6.1** A plan for each of the 13,379 settlements: a ring around the village, and how much to plough by region and nationwide
- **v6.2** Public deployment and open API

## Author

[Koncha Artyom](https://github.com/artyom129). MIT license.
