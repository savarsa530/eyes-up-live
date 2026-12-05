# Eyes Up: where we left off

_Last updated Dec 4, 2026 (Worker starts the Actions on a timer; ocean temperature view and Listen to the ocean, page only)._

## Stephanie needs to execute

### Ocean temperature + Listen to the ocean (#18, merged; about 10 min)
Page only (`#page`): a new **Ocean temperature** map view and a **Listen to the ocean** card. Nothing changes on the stream: the view isn't in `MAP_VIEWS` (it's in `PAGE_VIEWS`), and sound stops whenever the broadcast view opens.
1. **After merging, run Update live data by hand** (Actions tab). It now also saves `data/ocean.json` (NOAA OISST v2.1, 1° grid, plus 90 days at the Gulf of Maine point). Check the run log says `ocean: 2026-12-0x, ... ocean cells`. Not tested against NOAA from here (the build machine can't reach it); the query is the same one the Watch Room uses. Until the file exists, the page asks NOAA's ERDDAP directly, which may or may not be allowed by the browser.
2. **Open `#page` → Map view → Ocean temperature.** Red is warmer than normal, blue colder, gold ring is the Gulf of Maine. Move the pointer to read any spot in the corner card.
3. **Listen, with headphones if you can.** Sound on → **Hear the scale** first (−2 °C to +2 °C), then rest the pointer on the water, **Strangest water**, and **Gulf of Maine, 90 days**.
4. **Tell Claude what still doesn't read.** Settings at the top of the Listen code: `L_STEP` (°C per step, 0.5), `L_MAX` (how far the scale goes, 4 °C), `L_BASE` (the "normal" pitch, 330 Hz). The rest delay is 350 ms in `listen.rest`.
5. Size: `data/ocean.json` is about 220 KB and is rewritten only when NOAA posts a new day (so about one commit a day, not four).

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

### Rotating map views (#9, merged; about 10 min left)
1. ~~Start the job once / check the `sat` branch~~ **Done:** it ran on its own at 20:36 UTC Nov 29 with all six frames complete, and `sats.tle` came through (155 bright, 1,776 Starlink; the space station, Tiangong and Hubble included). The CelesTrak download works.
2. **Watch one full cycle on the stream** after OBS reloads the page (7 minutes): Clouds · last 6 hours (2 min) → Meteors · yesterday, replayed (3 min) → Satellites · live now (2 min). In the broadcast preview, the **V** key skips to the next view.
3. In the Clouds view, the corner card's clock should step through 6 hours and the newest hour should be about 40–90 minutes old. Until the job has run once, the Clouds view shows the newest single picture instead and says "The 6-hour loop isn't available right now".
4. Still worth a look (from Phase 3): northern Canada and Siberia at night. Infrared can't always tell very cold ground from cloud. If it looks wrong, it's tuning (`GEO_WARM`, `GEO_COLD`, in both `index.html` and `scripts/cloud_loop.py`).
5. If the Cloud loop Action starts failing, GitHub emails the repo owner by default. The loop on screen stays as it was, and its "N min old" tag keeps counting up, so it never passes for fresh.
6. **Decisions (the defaults below are what's built; say if you want any changed):** time per view A 2 min / B 3 min / C 2 min (`MAP_VIEWS`); order A → B → C; clouds only in A (`LIVE_CLOUDS_IN = []`); day/night, Moon, Look up circle and viewer photos in every view; aurora in A and C, off in B (`VIEW_LAYERS`); bottom panels don't follow the view yet.

### Worker starts the Actions on time (this PR, about 10 min)
GitHub's schedules were dropping most runs (Nov 29–Dec 2: Stream watch 5 of ~290, Cloud loop 6 of ~145, Update live data 4 of ~12). The Worker now keeps time with a Cloudflare Cron Trigger and starts each workflow. The workflows themselves are unchanged and keep their own schedules as a backup.
1. **Make the token:** fine-grained, `eyes-up-live` only, **Actions: Read and write** only, expiring in up to a year. Steps in `worker/README.md`.
2. From `worker/`: `npx wrangler secret put GH_TOKEN` (paste the token there), then `npx wrangler deploy`.
3. **Check:** the Worker's `/` says `"gh": true`; after the next :05 or :35 UTC, the Actions tab shows a Cloud loop run with trigger **workflow_dispatch**.
3b. **Stream watch is paused** (Dec 2) until the stream runs on its own: the workflow is disabled on GitHub and `STREAM_WATCH = "off"` in `worker/wrangler.toml`. To resume: Actions → Stream watch → **Enable workflow**, set `STREAM_WATCH = "on"`, `npx wrangler deploy`. Issue #13 (offline since Nov 30) is still open from before the pause.
4. Put a reminder on your calendar for the token's expiry date. When it lapses, the Worker's logs say `GitHub 401` and the page's "N min old" tags start counting up.

### Stream-watch notifications (paused, see above)
- GitHub → Settings → Notifications: make sure @mentions reach you by email or the GitHub app. The alert path (an issue that @-mentions you) hasn't fired for real yet; the first real outage is its first test.

### Satellites, last hour replayed (this PR)
Real time looked frozen (the space station crosses the map in ~45 min, under half a pixel a second). Now the Satellites view replays the last hour in 30 s, like the cloud loop. No new downloads: the page works out ~120,000 positions once an hour (a point a minute per satellite, in batches so it never stalls) from the orbits it already loads. The space station, Tiangong and Hubble are labelled in the replay; the live space-station marker still shows in #page's Everything view. Still every 7 minutes on the stream (Clouds 2 → Meteors 3 → Satellites 2).

### Camera coverage shading (#14, #15, merged)
1. **Run Update live data by hand** after merging (Actions tab). It adds `data/cameras.json` (GMN camera sites from Tammo Jan Dijkema's Meteor Map, blurred ~2 km by him, rounded to ~10 km by us) and saves which cameras caught meteors (`active` in meteors.json). Neither source could be reached from the build machine; tested against a copy of the sites file from his GitHub repo and synthetic GMN data.
2. **What the Meteors view now shows:** clear = cameras there recorded meteors yesterday; shaded = GMN cameras there that recorded nothing (clouds or offline); dimmed = no GMN camera within ~250 km (`COVER_KM`; a circle, since we have no pointing data). Without cameras.json it falls back to meteors only, and the Map key says "no meteors recorded here (no camera, or clouds)".
2b. **Nov 29 fix (after Steph saw active areas shaded):** only 274 of his 1,114 sites caught anything that day; the list also holds retired cameras, so "listed" isn't "here". Now a camera counts only if it caught a meteor in the last 14 days (`RECENT_DAYS`, history in `data/cameras-seen.json`, kept 60 days), and the reach around a camera is 350 km (99% of meteors land within ~320 km of a camera that saw them). History starts Nov 30, so for the first two weeks a camera clouded out yesterday shows as dimmed, not shaded.
3. **Known limits:** his sites file was last updated Sep 14, 2026, so newer cameras are missing (they still light up where they caught meteors). GMN's weblog (globalmeteornetwork.org/weblog/) lists each camera's status (All ok, Cloudy weather, Upload failure…), which could split "shaded" into cloudy vs offline; not built.

### 24-hour cloud loop (this PR, about 10 min after merging)
1. **Run Cloud loop by hand** (Actions tab → Cloud loop → Run workflow). The first run builds all 24 hours from scratch (old 6-hour frames had the model baked in, so they're rebuilt): expect a few minutes, about 24 NOAA mosaics of ~7 MB each. After that each run fetches about one new hour.
2. **Check the Cloud loop schedule actually fires.** As of Nov 29 evening it had only ever run by hand (20:36 UTC), and Stream watch (every 15 min) had never run on its own either. If it still hasn't fired by Nov 30, the reliable fix is a Cloudflare Worker cron that starts the job (needs a GitHub token as a Worker secret; ask first, it changes the Worker).
3. **Watch the Clouds view**: 24 hours in about 14 s (0.6 s an hour), a 1.5 s hold on the newest, then a fade back to the oldest. Above about 70° north and south the map is dimmed and empty: no satellite sees well there.
4. The stream computer now keeps 24 frames in memory (~540 KB each to download, ~4 MB each decoded). If the stream PC struggles, `HOURS` in `scripts/cloud_loop.py` is the knob (12 would still show movement).

### Meteor regions, replay restored (this PR)
Steph's feedback on #9: the whole-world still opening and squeezing a region's whole day into 53 s lost the animation and the meaning of timing and brightness (embers piled up into splotches). Now: no world opening; each region gets a minute and plays its busiest ~5 hours at the usual replay pace (a day in 5 minutes), with the same streaks, embers and brightest-three labels as the world replay. The card and panel name the hours shown. Camera coverage dimming stays.

### Meteor regions (#9, merged; about 10 min after merging)
1. **Watch one Meteors view on the stream** (3 min; press **V** until it comes up): North America, Europe, Australia and New Zealand, a minute each. The panel under the map should change with each region, then go back to the panel that was on before (a Look up tonight region starts its turn again from the top).
2. **After the next Update live data run**, the region panels switch from "of the brightest meteors on the map are here" to whole-day counts per region plus a camera count. Until then they say so on screen.
3. Decisions built as defaults (say if you want any changed): regions and their edges (`MET_REGIONS`, also `METEOR_REGIONS` in `scripts/update_data.py`); skip a region under 25 meteors (`MET_MIN`); dimming outside camera coverage only in the Meteors view, also on `#page`; the regional zoom is stream-only.
4. The zoomed map is softer: the Earth pictures are 2048 px wide, so a region is stretched about 3×. A sharper picture per region would fix it if it bothers you.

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

- **Rotating map views** (#9, if merged): the stream's map takes turns: **Clouds · last 6 hours** (one whole-globe satellite picture an hour, each melting continuously into the next, 2.5 s an hour, then a short hold and a fade back to the start, like a radar loop, a clock and "6 hours to HH:00 UTC" in the corner, an "N min old" tag), **Meteors · yesterday, replayed** (the existing replay, nothing else on the map but day/night, Moon, Look up circle, photos), **Satellites · live now** (~160 brightest with 10-min trails, 1 Starlink in 6, the space station, Tiangong and Hubble labelled). Each view has its own title card and only its own legend and sources in the Map key strip. The page's own 10-min GIBS fetching is off in the broadcast view (no view there draws it). `#page` has a Map view picker; "Everything" (with the newest clouds) is its default. Built fresh: the parked `!satview` patch wasn't in the repo, so view C was written from its description. Constants: `MAP_VIEWS`, `VIEW_LAYERS`, `LIVE_CLOUDS_IN`, `LOOP_STEP`, `LOOP_FADE`, `LOOP_HOLD`, `SKY_TRAIL`; in the job, `HOURS`, `STARLINK_EVERY`.

- **Satellite clouds** (Phase 3): NASA GIBS infrared from GOES-East, GOES-West and Himawari, loaded by the page itself every 10 minutes (no Action, no key). Cold pixels become a white veil; each satellite fades out towards the edge of its view. NOAA's hourly GMGSI mosaic (with Meteosat) fills Europe, Africa, the Middle East and India through the **Gap clouds** Action and the `sat` branch. The Open-Meteo model is left only near the poles. Pictures reach GIBS about 30–60 min after they're taken, and the screen says how old they are. Constants: `GEO_WARM`, `GEO_COLD`, `GEO_FULL`, `GEO_EDGE`, `GEO_W`/`GEO_H`, `GAP_T`.

Phases 1–3 and #9 are done and merged.

- **Tune-up before Phase 4** (this PR): the Cloud loop job no longer re-downloads the NOAA mosaic for an hour it already has, and leaves the `sat` branch alone when nothing is new; a frame with a source missing is retried only while its hour is under 2 hours old (`RETRY_HOURS`), and if a satellite stays down the loop still moves on with that region from the model (before, it stopped after 4 hours); the page reloads the loop only when its frames change and downloads only the new ones; past 3 hours old (`LOOP_STALE`) the Clouds title changes from "last 6 hours" to "6 hours to HH:00 UTC" with a "Stale" tag, and the Map key says stale too; the Satellites view works out trail points once a minute (measured in headless Chrome: ~3,510 → ~1,970 orbit calculations a second; the rest is the 1,776 Starlink dots); corner cards are rewritten only when their text changes.

## Next
- Phase 2 leftovers: where the chat sits in the frame; the Worker's optional `/chat` route (off) only if chat needs filtering or commands (reading every 60 s ≈ 7,200 of 10,000 daily units, every 120 s ≈ 3,600). A per-date historical meteor average would be a data project.

- Phase 3 leftovers: (1) cold ground read as cloud in winter (see above). (2) The NOAA mosaic is hourly and coarser (about 8 km vs 2 km), so the gap area is a little softer and older; the Map key shows both ages. (3) `GAP_T` (NOAA's 0–255 scale to °C) was matched against NASA's GOES-East picture for one hour on Nov 29; if Europe/Africa look much cloudier or clearer than the Americas, that table is the place to tune. (4) Built as one blended layer, not the "alternating" in the original plan (Steph confirmed the blend).

- Satellites view: the Starlink dots are now most of its work (~1,780 of ~1,970 calculations a second). They move under a pixel a second at full size, so updating them every 2–3 s would roughly halve it again, if the stream computer ever struggles.

- #9 leftovers: (1) the bottom panels could follow the map view (meteor numbers during Meteors, etc.). (2) Thunderstorms that grow and vanish within an hour ghost in and out of the cloud loop rather than move; that's hourly frames, not a bug. (3) The 10-minute NASA frames aren't used by the loop; they're kept for Phase 4's regional zoom. (4) Each loop frame is ~540 KB; since the tune-up the page downloads only new frames (about one an hour), not all six.

Phase 4 is the regional zoom forecast (Open-Meteo is free only while non-commercial), then multi-platform chat once there's a second platform.

## Smaller ideas not yet built
- Durable viewer record: keep the peak in Cloudflare KV so it survives cache clears and shows on `#page` ("Peak today" / "All-time").

## Useful facts
- GIBS (no key): latest time per layer from `/wmts/epsg4326/best/1.0.0/{layer}/default/2km/all/{from}--{to}.xml`; whole-globe picture from the WMS `GetMap` with an explicit `TIME`. A time GIBS hasn't drawn yet comes back as an empty 4 KB PNG with status 200, so the page steps back 10 min. Colours map to °C through `/colormaps/v1.3/Clean_Longwave_Infrared_Window_Band.xml`. CORS is open (`*`).
- Cloud loop job: one run from scratch takes ~35 s here (24 fetches); a run that only copies takes ~3 s. Frames are named `loop-YYYYMMDDTHHZ.png`; `cloud-loop.json` lists each frame's hour, sources and anything missing. A frame with a source missing is rebuilt on the next run, so it heals once the source catches up.
- GMGSI: `https://noaa-gmgsi-pds.s3.amazonaws.com`, files under `GMGSI_LW/YYYY/MM/DD/HH/`, about 7 MB NetCDF each, posted about 35 min after the hour. Grid is 4999 × 3000, regular in longitude, uneven (Mercator-like) in latitude, 72.7°S to 72.7°N. Its 0–255 value rises as it gets colder. NOAA asks for credit and that altered data isn't called original NOAA data.
- The "Look Up - Live" cloud environment now allows `gibs.earthdata.nasa.gov`, so future sessions can check GIBS.
- Worker: `https://eyes-up-youtube.stephanieasavard.workers.dev`. `/` is a health check (`"key": true`), `/audience` returns `{now, sub, live, videoId}`. It allows `https://savarsa530.github.io` and localhost origins.
- Worker caching: viewers 1 min, subscribers 15 min, live-video lookup 10 min (30 min while offline). The audience route uses about 1,800 of the 10,000 daily quota units.
- YouTube rounds subscriber counts over 1,000 to three significant figures (from memory).
- Constants to tweak in `index.html`: `PHOTO_UNLOCK`, `MILESTONES`, `CHEER_HOURS`, `SET_MS`, `SETS_PER_VISIT`, `ROT_MS`, `MEAN_MS`, `MEANS_PER_VISIT`, `SHOWERS`, `MUSIC_CREDIT`.
