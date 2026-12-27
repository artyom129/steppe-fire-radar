# Steppe Fire Radar: portfolio note

**Who it is for:** villages, farmers and district akimats in the Kazakh steppe, and the journalists and volunteers who follow fire season.

**Their pain:** grass fires run across the steppe every summer and autumn, and satellite monitoring goes to emergency services, not to the people in the fire's path. Nobody outside those services gets a map that says which village the fire reaches and when.

**What was built:**

- Live hotspots from NASA FIRMS (VIIRS on NOAA-20 and NOAA-21), grouped into fires, with gas flares and plants filtered out by how many days they glow
- Hourly weather at each fire from Open-Meteo and the CSIRO grassland fire model (Cheney et al. 1998), turned into +1, +3, +6 and +12 hour zones shaped by the wind
- A land cover grid of all Kazakhstan from ESA WorldCover (2 MB, bundled): forest, steppe, fields, reeds, water and towns each burn at their own rate or stop the fire, and the zones come from a minimum-travel-time search over the grid (numba), so they bend around lakes and leave towns out
- Roads, railways, rivers and canals from OpenStreetMap as fire breaks: the width of the bare ground and the strength of the fire decide whether it gets across (Wilson 1988)
- Grass dryness from MODIS satellite greenness against each area's five-year range, using only images already published at forecast time
- 13,379 settlements and the 20 current regions, each village with an arrival time
- A full-screen WebGL map (MapLibre GL 6) in Kazakh, Russian and English: plain panels that state the arrival time for each village, a phone bottom sheet, and "check my location"
- A Telegram bot written against the Bot API directly: subscribe a village or a pin, get one message per fire when the danger grows
- A replay of the June 2023 Semey Ormany fire, scored only against later satellite observations
- The whole 2025 season from the FIRMS yearly archive: 18,888 fires, the worst days, the largest fires and every region, with a day-by-day time-lapse on the map
- An installable app that works with no signal: the fire model rewritten in JavaScript runs in a web worker on the bundled 42-million-cell grid, so anyone can tap a point, set the wind, draw a ploughed strip and see which villages it saves
- A plan for every village in the fire's path: where to plough the shortest strip that holds the fire and when to start, which road to leave by and until when. The strip is a minimum cut over the grid, with lakes, rivers and wide roads as free parts of the shield. The way out is searched on 195,000 km of OpenStreetMap roads and keeps clear of every fire nearby. All of it runs in the browser

**Proof:** on the 2023 replay, dryness by calendar warned 0 of the 9 villages the fire reached. Satellite dryness with the v3.0 ellipse warned 2 of 9, 14.7 hours ahead, with 31 false alarms. Land cover (v4.0) made it 3 of 9 with 22, and roads and rivers (v4.1) brought the false alarms down to 14. The replay also showed where the data ends: the night run that reached Uspenka (8.6 km in 51 minutes) came with a squall that ERA5 does not show. It is also why the forecast horizon went from 3 to 12 hours: satellites pass about 11 hours apart.

The browser model gives the same arrival time as the server one in every cell on five landscapes, and the server model confirms the strips the browser finds around five real villages. There are 135 tests, and CI runs on Python 3.12 to 3.14. The bot is tested against a fake Bot API only; it has not run against real Telegram yet.

**Stack:** Python, FastAPI, httpx2, Shapely, NumPy, SQLite, MapLibre GL, OpenFreeMap vector tiles, vanilla JS (ES modules, web worker, service worker).
