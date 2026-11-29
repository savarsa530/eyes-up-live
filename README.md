# Eyes Up (mockup)

*Lights off, eyes up.*

Tonight's sky for the stream: aurora, clear skies, the space station, fireballs, viewer sky photos, and a rotating "Look up tonight" section with three levels: Backyard Stargazer, Star Hopper, Deep-Sky Hunter.

Static files, same as the ocean page, so it can sit on GitHub Pages for free.

## Real vs sample
- **Real, worked out in the page:** day and night, the Moon (phase, where it's overhead, next full and new moon), the next meteor shower peak (usual date), and every "Look up tonight" pick with its hint chart drawn from real star positions. Each pick is checked for that region at 9 pm local tonight: high enough to see, and kept away from a bright Moon for the harder levels. Bright planets that are up are listed too.
- **Invented sample data:** aurora, clouds, the space station's orbit, fireballs and viewer photos (the photos are painted by the page, not real pictures).

## Views
- `index.html`: the broadcast frame, a fixed 1920×1080 screen scaled to fit, with Page view and Clean stream view buttons under it.
  - Top: world clocks with dates, and Watching / Record / Subscribers (made-up numbers; live, from the YouTube Data API), then a ticker.
  - Middle: the whole Earth, full width.
  - Bottom: "The sky tonight" (Moon, next full moon, next meteor shower) stays put; beside it a panel rotates every 18 seconds (Look up tonight, a viewer photo, overhead right now), and every sixth turn a "send your sky" message covers the whole banner. The right arrow key skips to the next panel.
- `index.html#stream`: the same frame with no buttons. Point the streaming software at this.
- `index.html#page`: the scrolling page with all the controls.

## What a live version would use
- Aurora: NOAA SWPC OVATION forecast, `ovation_aurora_latest.json`. Public.
- Fireballs: NASA/JPL fireball and bolide data (public) only logs the biggest few a month. Hourly and daily counts against an average would need American Meteor Society reports (paid member API key) plus your own stored history.
- Space station: public orbit data (CelesTrak), refreshed daily, position computed in the page.
- Clouds: a free weather model such as Open-Meteo.
- Viewer photos: dedicated email inbox, approved by hand, pinned to the town only.

## Files
- `index.html`: the page.
- `astronomy.browser.min.js`: Astronomy Engine by Don Cross (MIT license), for sky positions.
- `earth-day.jpg`, `earth-night.jpg`: NASA Blue Marble and Black Marble imagery (public domain).
