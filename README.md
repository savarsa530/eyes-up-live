# Eyes Up

*Lights off, eyes up.*

Tonight's sky for the stream: aurora, clear skies, the space station, fireballs, viewer sky photos, and a rotating "Look up tonight" section with three levels: Backyard Stargazer, Star Hopper, Deep-Sky Hunter.

Static files, same as the ocean page, so it can sit on GitHub Pages for free.

## Real v## Where the data comes from
- **Computed in the page:** day and night, the Moon (phase, where it's overhead, next full and new moon), the next meteor shower peak (usual date), planets, and every "Look up tonight" pick with its hint chart drawn from real star positions.
- **Aurora and Kp:** NOAA SWPC (OVATION forecast and planetary K index), fetched by the page every 15 minutes.
- **Space station:** CelesTrak orbit elements, position computed in the page with satellite.js.
- **Clouds:** Open-Meteo weather model, current cloud cover on a 6° grid. Coarse, so it's drawn as a soft veil.
- **Fireballs:** NASA/JPL CNEOS reports. Only the biggest few a month, and they often appear weeks after the event, so they're shown with their dates.
- **Viewer photos:** `photos.json`. Add an approved photo (put the image in `photos/`) as `{"lat": .., "lon": .., "place": "Town, Country", "who": "name or @handle", "what": "short caption", "src": "photos/file.jpg"}`. Until there's one, the page invites people to send theirs.
- **Watching / Record / Subscribers:** hidden until a YouTube Data API key and channel ID are filled in (`const YT` in `index.html`).

`data/` (clouds, fireballs, space station orbit) is refreshed every 6 hours by the **Update live data** GitHub Action (`scripts/update_data.py`). It can also be run by hand from the Actions tab.

- `index.html`: the broadcast frame, a fixed 1920×1080 screen scaled to fit, with Page view and Clean stream view buttons under it.
  - Top: world clocks with dates, Watching / Record / Subscribers once the YouTube API key is set, then a ticker.
  - Middle: the whole Earth, full width.
  - Bottom: "The sky tonight" (Moon, next full moon, next meteor shower) stays put; beside it a panel rotates every 18 seconds (Look up tonight, a viewer photo, overhead right now), and every sixth turn a "send your sky" message covers the whole banner. The right arrow key skips to the next panel.
- `index.html#stream`: the same frame with no buttons. Point the streaming software at this.
- `index.html#page`: the scrolling page with all the controls.

## Files
- `index.html`: the page.
- `astronomy.browser.min.js`: Astronomy Engine by Don Cross (MIT license), for sky positions.
- `satellite.min.js`: satellite.js (MIT license), for the space station's position.
- `earth-day.jpg`, `earth-night.jpg`: NASA Blue Marble and Black Marble imagery (public domain).
