# Eyes Up: where we left off

_Last updated Nov 29, 2026 (Phase 3 session)._

## Stephanie needs to execute

### Music under the stream (one sitting, about 30 min)
The page already shows the credit (`MUSIC_CREDIT` in `index.html`); the music itself is set up in OBS.
1. **Get the tracks.** Download 4–6 ambient tracks from scottbuckley.com.au. On each track's page, confirm it says **CC BY 4.0**. Several tracks avoid a 3-minute loop.
2. **Add them in OBS.** Sources → + → **VLC Video Source** → add the tracks → tick **Loop playlist** and **Shuffle**. No VLC option? Install VLC and restart OBS, or use one **Media Source** per track with Loop on.
3. **Set the volume.** Quiet under the stream: start around −20 to −25 dB in the Audio Mixer, adjust by ear.
4. **Credit it in the stream description.** Copy the exact attribution wording from his site (from memory, it's close to *"Music by Scott Buckley – released under CC-BY 4.0. www.scottbuckley.com.au"*). Where it goes depends on how OBS connects:
   - Stream key in OBS (Settings → Stream shows a key): YouTube Studio → Create → Go live → **Stream** tab → Edit. Believed to carry over to each new broadcast on that key.
   - OBS linked to the YouTube account ("Manage Broadcast" button): OBS's Manage Broadcast box. Not sure it's remembered between broadcasts.
   - YouTube Studio → Settings → Upload defaults: may or may not apply to live streams; don't rely on it alone.
5. **Check after the next fresh start.** Open the live video's description and confirm the credit survived. That answers which place keeps it.
6. Changing artist or source later: update `MUSIC_CREDIT` in `index.html` and the README credits.

### Chat on screen (after the Phase 2 PR is merged, about 20 min)
1. **Moderation first.** YouTube Studio → Settings → Community → Automated filters: add blocked words, and set *Hold potentially inappropriate messages for review*. Unattended 24/7, anything that gets through is on air.
2. **Add the chat.** OBS → Sources → + → **Browser** → URL `https://savarsa530.github.io/eyes-up-live/chat.html` (check the exact Pages address). Start around 420 × 640.
3. **Decide where it sits.** The 1920×1080 frame has no empty space, so the chat will cover part of the map. The Pacific edge on the right is the least busy area. Moving the layout to make room is a separate change; say so if you want it.
4. **Check it during a live broadcast**, then again after the next fresh start (new video ID). Not tested from here: YouTube isn't reachable from the build machine and there was no live stream to test against. If the box stays blank, use YouTube's pop-out chat URL directly in OBS (`https://www.youtube.com/live_chat?is_popout=1&v=VIDEO_ID`) and tell Claude what happened.

### Check the usual shower rates
- The `SHOWERS` table in `index.html` holds each shower's usual peak ZHR (Quadrantids 80, Lyrids 18, Eta Aquariids 50, Perseids 100, Draconids varies, Orionids 20, Leonids 15, Geminids 150, Ursids 10). These were entered from memory of the IMO calendar because imo.net was blocked from the build machine. Compare them with the current IMO Meteor Shower Calendar (imo.net) and fix any that differ.

### Satellite clouds (Phase 3, after the PR is merged, about 10 min)
1. **Start the hourly job once.** GitHub → Actions → **Gap clouds (hourly)** → Run workflow. It runs by itself at :47 past every hour after that, but the first run makes the `sat` branch the page reads. Until it has run, Europe, Africa and India show the old model veil (and the Map key says so).
2. Check the run went green and that a `sat` branch now exists with `gap-clouds.png` in it.
3. Watch the stream for a few minutes after OBS reloads the page. Clouds everywhere except near the poles should be crisp; the Map key should read "NASA satellite, every 10 min, N min old · NOAA hourly mosaic over Europe, Africa and India, N min old · model … at the poles".
4. Look at northern Canada and Siberia at night. Infrared can't always tell very cold ground from cloud, so they may look more clouded than they are. If it looks wrong, say so: it's tuning (`GEO_WARM`, `GEO_COLD`), not a bug hunt.
5. If the Gap clouds Action starts failing, GitHub emails the repo owner by default. The page falls back to the model on its own when a picture is over 3 h old.

### Stream-watch notifications
- GitHub → Settings → Notifications: make sure @mentions reach you by email or the GitHub app. The alert path (an issue that @-mentions you) hasn't fired for real yet; the first real outage is its first test.

## Live now (all on `main`)
- Audience numbers (Watching / Record / Subscribers) through the Worker; the key never reaches the page.
- `#page`: subscriber progress toward the photo unlock, and a watch-live link in the header.
- By the numbers: one topic per set, 15 s per set, two sets per visit.
- Milestone thank-you panel at 10, 25, 50, 75, 100, 150 … subscribers, 6 hours in the rotation. Press **M** in the broadcast view to preview.
- Stream watch Action every 15 min (alerts can lag up to about 45 min).
- Look up tonight on one clock: the map highlights only what the bottom panel is about.
- Map legend and credits moved into the **Map key** strip under the Tonight ticker (broadcast view only).

- **What does this mean?** (Phase 2, if merged): a panel in the rotation explains two terms per visit (Kp, aurora chance, ZHR, magnitude, shower vs sporadic, Moon phase), each with today's number and whether it's live, forecast, yesterday or a usual rate. `#page` lists all of them under "What the numbers mean". Constants: `MEAN_MS`, `MEANS_PER_VISIT`.
- `chat.html` (Phase 2, if merged): YouTube chat for OBS that follows the live video ID through the Worker.

- **Satellite clouds** (Phase 3, if merged): NASA GIBS infrared from GOES-East, GOES-West and Himawari, loaded by the page itself every 10 minutes (no Action, no key). Cold pixels become a white veil; each satellite fades out towards the edge of its view. NOAA's hourly GMGSI mosaic (with Meteosat) fills Europe, Africa, the Middle East and India through the **Gap clouds** Action and the `sat` branch. The Open-Meteo model is left only near the poles. Pictures reach GIBS about 30–60 min after they're taken, and the screen says how old they are. Constants: `GEO_WARM`, `GEO_COLD`, `GEO_FULL`, `GEO_EDGE`, `GEO_W`/`GEO_H`, `GAP_T`.

Phases 1 and 2 are done. Phase 3 is in a pull request.

## Next
- Phase 2 leftovers: where the chat sits in the frame; the Worker's optional `/chat` route (off) only if chat needs filtering or commands (reading every 60 s ≈ 7,200 of 10,000 daily units, every 120 s ≈ 3,600). A per-date historical meteor average would be a data project.

- Phase 3 leftovers: (1) cold ground read as cloud in winter (see above). (2) The NOAA mosaic is hourly and coarser (about 8 km vs 2 km), so the gap area is a little softer and older; the Map key shows both ages. (3) `GAP_T` (NOAA's 0–255 scale to °C) was matched against NASA's GOES-East picture for one hour on Nov 29; if Europe/Africa look much cloudier or clearer than the Americas, that table is the place to tune. (4) Built as one blended layer, not the "alternating" in the original plan (Steph confirmed the blend).

Phase 4 is the regional zoom forecast (Open-Meteo is free only while non-commercial), then multi-platform chat once there's a second platform.

## Smaller ideas not yet built
- Durable viewer record: keep the peak in Cloudflare KV so it survives cache clears and shows on `#page` ("Peak today" / "All-time").

## Useful facts
- GIBS (no key): latest time per layer from `/wmts/epsg4326/best/1.0.0/{layer}/default/2km/all/{from}--{to}.xml`; whole-globe picture from the WMS `GetMap` with an explicit `TIME`. A time GIBS hasn't drawn yet comes back as an empty 4 KB PNG with status 200, so the page steps back 10 min. Colours map to °C through `/colormaps/v1.3/Clean_Longwave_Infrared_Window_Band.xml`. CORS is open (`*`).
- GMGSI: `https://noaa-gmgsi-pds.s3.amazonaws.com`, files under `GMGSI_LW/YYYY/MM/DD/HH/`, about 7 MB NetCDF each, posted about 35 min after the hour. Grid is 4999 × 3000, regular in longitude, uneven (Mercator-like) in latitude, 72.7°S to 72.7°N. Its 0–255 value rises as it gets colder. NOAA asks for credit and that altered data isn't called original NOAA data.
- The "Look Up - Live" cloud environment now allows `gibs.earthdata.nasa.gov`, so future sessions can check GIBS.
- Worker: `https://eyes-up-youtube.stephanieasavard.workers.dev`. `/` is a health check (`"key": true`), `/audience` returns `{now, sub, live, videoId}`. It allows `https://savarsa530.github.io` and localhost origins.
- Worker caching: viewers 1 min, subscribers 15 min, live-video lookup 10 min (30 min while offline). The audience route uses about 1,800 of the 10,000 daily quota units.
- YouTube rounds subscriber counts over 1,000 to three significant figures (from memory).
- Constants to tweak in `index.html`: `PHOTO_UNLOCK`, `MILESTONES`, `CHEER_HOURS`, `SET_MS`, `SETS_PER_VISIT`, `ROT_MS`, `MEAN_MS`, `MEANS_PER_VISIT`, `SHOWERS`, `MUSIC_CREDIT`.
