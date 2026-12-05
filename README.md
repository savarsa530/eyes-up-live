# Eyes Up

*Lights off, eyes up.*

Tonight's sky for the stream: aurora, clear skies, the space station, meteors, viewer sky photos, and a rotating "Look up tonight" section with three levels: Backyard Stargazer, Star Hopper, Deep-Sky Hunter.

Static files, same as the ocean page, so it can sit on GitHub Pages for free.

## Where the data comes from
- **Computed in the page:** day and night, the Moon (phase, where it's overhead, next full and new moon), the next meteor shower peak (usual date), planets, and every "Look up tonight" pick with its hint chart drawn from real star positions.
- **Aurora and Kp:** NOAA SWPC (OVATION forecast and planetary K index), fetched by the page every 15 minutes.
- **Space station:** CelesTrak orbit elements, position computed in the page with satellite.js.
- **Satellites view:** CelesTrak orbits for the ~160 brightest satellites (the "visual" group), Tiangong, Hubble and one Starlink satellite in six, fetched every 6 hours by the **Cloud loop** Action into `sats.tle` on the `sat` branch; positions and 10-minute trails are worked out live in the page.
- **Clouds:** three sources, best first, each named with its own age in the Map key:
  1. NASA GIBS infrared (GOES-East, GOES-West, Himawari), fetched by the page every 10 minutes; GIBS publishes each picture about 30–60 min after it's taken. Covers the Americas, the Pacific, East Asia and Australia.
  2. NOAA's hourly global mosaic (GMGSI, which includes EUMETSAT's Meteosat) for the gap GIBS doesn't cover: Europe, Africa, the Middle East, India. The **Cloud loop** Action (`.github/workflows/cloud-loop.yml`, `scripts/cloud_loop.py`, using `scripts/gap_clouds.py` for the download) averages it to 0.25° and saves `gap-clouds.png` + `gap-clouds.json` on the `sat` branch, which is replaced each run. The page reads them from there.
  3. The Open-Meteo weather model (6° grid, soft veil) only near the poles, where no geostationary satellite sees well, or wherever a feed is down.
  Cold pixels are drawn as cloud. Tuning constants: `GEO_WARM`, `GEO_COLD`, `GEO_FULL`, `GEO_EDGE`, `GAP_T` (the same numbers are in `scripts/cloud_loop.py`; change both).
- **Cloud loop (the stream's Clouds view):** every 30 minutes the **Cloud loop** Action builds one whole-globe picture per hour for the last 24 hours from the satellite sources (not the model: near the poles it leaves nothing, and the page dims them), taken at exactly that hour, and saves them with `cloud-loop.json` on the `sat` branch. Past hours are copied from the previous run, so each run normally fetches only the newest hour. The loop ends at the newest hour that has every source (usually 40–90 min old); if an older hour is missing a source, that region is left empty and the frame says so. The page plays it like a radar loop (see Clouds below).
- **Ocean temperature (page only):** NOAA OISST v2.1 near real time, through [NOAA CoastWatch ERDDAP](https://coastwatch.pfeg.noaa.gov/erddap/): the difference from the 1991–2020 normal for the date, a daily analysis about a day behind, on a 1° grid, plus the last 90 days at one point in the Gulf of Maine. Saved as `data/ocean.json` by the **Update live data** Action (rewritten only when NOAA posts a new day). Shown in the page's Ocean temperature view and its **Listen to the ocean** card, never on the stream.
- **Meteors:** [Global Meteor Network](https://globalmeteornetwork.org/) (CC BY 4.0). Meteors filmed by GMN cameras worldwide in the latest full day of their trajectory data (`traj_summary_yesterday.txt`), the brightest 900 drawn on the map (plus the brightest 500 in each zoom region, and whole-day totals per region), plus shower names and the 24-hour visual ZHR forecast from the [GMN meteor shower flux page](https://globalmeteornetwork.org/flux/). Reference: Vida, D. et al. (2021), *The Global Meteor Network: Methodology and first results*, Monthly Notices of the Royal Astronomical Society 506(4), 5046–5074.
- **Viewer photos:** unlock at 100 subscribers (`PHOTO_UNLOCK` in `index.html`). Privacy: pinned to the middle of the sender's **country, or continent if they prefer**, never a town. Add an approved photo (image in `photos/`, location data stripped) to `photos.json` as `{"lat": .., "lon": .., "place": "Norway", "who": "name or @handle", "what": "short caption", "src": "photos/file.jpg"}` using the country or continent centre point.
- **Usual shower rates:** a fixed table of each major shower's usual peak ZHR, after the International Meteor Organization's shower calendar (`SHOWERS` in `index.html`). Used only in the "What does this mean?" panel, labelled "usual rate".
- **Watching / Record / Subscribers:** YouTube Data API, read through the Eyes Up Cloudflare Worker (`worker/`), which keeps the API key private. The page only knows the Worker's address (`const YT` in `index.html`). Milestones and the photo unlock use the same count.

`data/` (clouds, meteors, space station orbit, ocean temperature) is refreshed every 6 hours by the **Update live data** GitHub Action (`scripts/update_data.py`). It can also be run by hand from the Actions tab.

- `index.html`: the broadcast frame, a fixed 1920×1080 screen scaled to fit, with Page view and Clean stream view buttons under it.
  - Top: world clocks with dates, Watching / Record / Subscribers once the YouTube API key is set, then a ticker.
  - Middle: the whole Earth, full width. The map takes turns between three views, each with a title card in the corner and its own legend and sources in the Map key: **Clouds · last 24 hours** (2 min), **Meteors · yesterday, replayed** (3 min: a zoom into each region with enough cameras, North America, Europe, Australia and New Zealand, a minute each, each playing its busiest stretch of yesterday, about 5 hours, at the same pace as the world replay, a day in 5 minutes; areas no camera watched are dimmed, and the bottom panel follows with that region's numbers, after which the rotation picks up where it was interrupted, so every Look up tonight region keeps its full turn; settings `MET_REGIONS`, `MET_MIN`), **Satellites · the last hour, replayed** (2 min: once an hour the page works out every satellite's track over the hour just gone, a point a minute, from the CelesTrak orbits it already has, and plays that hour in 30 s, about 4 times per visit; real time is too slow to see on a whole-globe map; settings `SKY_HOUR`, `SKY_PLAY_MS`, `SKY_TRAIL`; rocket stages amber, satellites white, one bright object circled and named every 6 s (`SPOT_MS`, plain descriptions in `SAT_WHAT`), and the panel under the map follows with counts by kind and what the circled one is). Day and night, the Moon, the Look up tonight circle and viewer photos show in every view; aurora in Clouds and Satellites. The `V` key skips to the next view. Settings: `MAP_VIEWS`, `VIEW_LAYERS`, `LIVE_CLOUDS_IN` (views that should also show the newest clouds; empty by default), `LOOP_STEP`, `LOOP_HOLD`, `LOOP_FADE` (the cloud loop plays like a radar loop: each hour melts continuously into the next, 0.6 s an hour, a short hold on the newest, then it fades back to the oldest and plays again, about 16 s a loop; the poles, where no satellite sees well, are left out and dimmed: `POLE_FROM`, `POLE_DIM`).
  - Bottom: "The sky tonight" (Moon, next full moon, next meteor shower) stays put; beside it a panel rotates every 18 seconds (Look up tonight, a viewer photo, By the numbers, What does this mean?), and every sixth turn a "send your sky" message covers the whole banner. The right arrow key skips to the next panel.
- `index.html#stream`: the same frame with no buttons. Point the streaming software at this.
- `index.html#page`: the scrolling page with all the controls, including a Map view picker (Everything, with the newest clouds, is the default; Ocean temperature is offered here only), **Listen to the ocean** (sonification: each reading is a reference note for "normal" and then the water, a whole tone up or down per 0.5 °C, warm as a bell and cold as a soft hollow tone, panned west to east; plus a scale to learn it, the strangest water, and 90 days of the Gulf of Maine; no sound on the stream), and "What the numbers mean" (every definition with today's number).
- `chat.html`: YouTube live chat for an OBS browser source. Follows the current live video through the Worker, so it survives fresh starts. Turn on blocked words and hold-for-review in YouTube Studio first.

## Credits
- Global Meteor Network — meteor trajectories, shower names and activity forecast, CC BY 4.0. https://globalmeteornetwork.org/
- Meteor Map by Tammo Jan Dijkema — GMN camera sites (each moved a random ~2 km for privacy; Eyes Up rounds to ~10 km), used for the Meteors view's coverage shading. GPL-3.0. https://tammojan.github.io/meteormap/ · https://github.com/tammojan/meteormap
- NOAA Space Weather Prediction Center — OVATION aurora forecast and planetary K index. https://www.swpc.noaa.gov/
- CelesTrak — orbit elements for the space station and the Satellites view. https://celestrak.org/
- NASA GIBS — satellite cloud imagery (GOES-East and GOES-West from NOAA, Himawari from JMA). "We acknowledge the use of imagery provided by services from NASA's Global Imagery Browse Services (GIBS), part of NASA's Earth Science Data and Information System (ESDIS)." https://www.earthdata.nasa.gov/engage/open-data-services-software/earthdata-developer-portal/gibs-api
- NOAA/NESDIS GMGSI (Global Mosaic of Geostationary Satellite Imagery), via the NOAA Open Data Dissemination program — satellite clouds over Europe, Africa and India; blends GOES, Himawari and EUMETSAT's Meteosat-10 and Meteosat-9. Averaged and recoloured by Eyes Up, so not the original NOAA product. https://registry.opendata.aws/noaa-gmgsi/
- Open-Meteo — cloud cover near the poles, CC BY 4.0. https://open-meteo.com/
- NOAA OISST v2.1 (NOAA NCEI), via NOAA CoastWatch ERDDAP — ocean temperature against the 1991–2020 normal (page only). https://www.ncei.noaa.gov/products/optimum-interpolation-sst
- Astronomy Engine (Don Cross, MIT) and satellite.js (MIT) — sky and orbit maths.
- NASA Earth Observatory — Blue Marble and Black Marble imagery.
- International Meteor Organization — usual peak rates per meteor shower. https://www.imo.net/
- Scott Buckley — music under the stream, CC BY 4.0. https://www.scottbuckley.com.au/

The stream shows the credits in the Map key strip and the ticker; the page lists every source in its footer.

## Files
- `index.html`: the page.
- `chat.html`: live chat for OBS (see above).
- `astronomy.browser.min.js`: Astronomy Engine by Don Cross (MIT license), for sky positions.
- `satellite.min.js`: satellite.js (MIT license), for the space station's and the satellites' positions.
- `scripts/cloud_loop.py`: the Cloud loop Action (24-hour cloud frames, the newest NOAA mosaic, satellite orbits). `scripts/gap_clouds.py`: NOAA download and regrid, used by it.
- `earth-day.jpg`, `earth-night.jpg`: NASA Blue Marble and Black Marble imagery (public domain).
