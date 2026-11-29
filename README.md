# Eyes Up

*Lights off, eyes up.*

Tonight's sky for the stream: aurora, clear skies, the space station, meteors, viewer sky photos, and a rotating "Look up tonight" section with three levels: Backyard Stargazer, Star Hopper, Deep-Sky Hunter.

Static files, same as the ocean page, so it can sit on GitHub Pages for free.

## Real v## Where the data comes from
- **Computed in the page:** day and night, the Moon (phase, where it's overhead, next full and new moon), the next meteor shower peak (usual date), planets, and every "Look up tonight" pick with its hint chart drawn from real star positions.
- **Aurora and Kp:** NOAA SWPC (OVATION forecast and planetary K index), fetched by the page every 15 minutes.
- **Space station:** CelesTrak orbit elements, position computed in the page with satellite.js.
- **Clouds:** Open-Meteo weather model, current cloud cover on a 6° grid. Coarse, so it's drawn as a soft veil.
- **Meteors:** [Global Meteor Network](https://globalmeteornetwork.org/) (CC BY 4.0). Meteors filmed by GMN cameras worldwide in the latest full day of their trajectory data (`traj_summary_yesterday.txt`), the brightest 900 drawn on the map, plus shower names and the 24-hour visual ZHR forecast from the [GMN meteor shower flux page](https://globalmeteornetwork.org/flux/). Reference: Vida, D. et al. (2021), *The Global Meteor Network: Methodology and first results*, Monthly Notices of the Royal Astronomical Society 506(4), 5046–5074.
- **Viewer photos:** unlock at 100 subscribers (`PHOTO_UNLOCK` in `index.html`). Privacy: pinned to the middle of the sender's **country, or continent if they prefer**, never a town. Add an approved photo (image in `photos/`, location data stripped) to `photos.json` as `{"lat": .., "lon": .., "place": "Norway", "who": "name or @handle", "what": "short caption", "src": "photos/file.jpg"}` using the country or continent centre point.
- **Watching / Record / Subscribers:** YouTube Data API, read through the Eyes Up Cloudflare Worker (`worker/`), which keeps the API key private. The page only knows the Worker's address (`const YT` in `index.html`). Milestones and the photo unlock use the same count.

`data/` (clouds, meteors, space station orbit) is refreshed every 6 hours by the **Update live data** GitHub Action (`scripts/update_data.py`). It can also be run by hand from the Actions tab.

- `index.html`: the broadcast frame, a fixed 1920×1080 screen scaled to fit, with Page view and Clean stream view buttons under it.
  - Top: world clocks with dates, Watching / Record / Subscribers once the YouTube API key is set, then a ticker.
  - Middle: the whole Earth, full width.
  - Bottom: "The sky tonight" (Moon, next full moon, next meteor shower) stays put; beside it a panel rotates every 18 seconds (Look up tonight, a viewer photo, overhead right now), and every sixth turn a "send your sky" message covers the whole banner. The right arrow key skips to the next panel.
- `index.html#stream`: the same frame with no buttons. Point the streaming software at this.
- `index.html#page`: the scrolling page with all the controls.

## Credits
- Global Meteor Network — meteor trajectories, shower names and activity forecast, CC BY 4.0. https://globalmeteornetwork.org/
- NOAA Space Weather Prediction Center — OVATION aurora forecast and planetary K index. https://www.swpc.noaa.gov/
- CelesTrak — space station orbit elements. https://celestrak.org/
- Open-Meteo — cloud cover, CC BY 4.0. https://open-meteo.com/
- Astronomy Engine (Don Cross, MIT) and satellite.js (MIT) — sky and orbit maths.
- NASA Earth Observatory — Blue Marble and Black Marble imagery.
- Scott Buckley — music under the stream, CC BY 4.0. https://www.scottbuckley.com.au/

The stream shows the credits in the Map key strip and the ticker; the page lists every source in its footer.

## Files
- `index.html`: the page.
- `astronomy.browser.min.js`: Astronomy Engine by Don Cross (MIT license), for sky positions.
- `satellite.min.js`: satellite.js (MIT license), for the space station's position.
- `earth-day.jpg`, `earth-night.jpg`: NASA Blue Marble and Black Marble imagery (public domain).
