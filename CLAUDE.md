# Eyes Up: notes for Claude

**Start here: read `NEXT.md`.** It holds where the work stands, what Stephanie has left to do by hand, and what's next. Update it at the end of each session.

## How this project works
- Static site on GitHub Pages (`main` is live). OBS at home shows `index.html#stream`; `#page` is the public page.
- `data/` is refreshed every 6 hours by the **Update live data** Action (`scripts/update_data.py`).
- YouTube numbers come from the Cloudflare Worker `eyes-up-youtube` (source in `worker/`). The API key is the Worker secret `YT_KEY`.
- **Stream watch** Action (`.github/workflows/stream-watch.yml`) opens a `stream-down` issue that @-mentions the owner when the stream is offline.

## Rules
- Never put an API key or other secret in the repo or the page. Don't change the deployed Worker or its secret without asking.
- Credit every data source and the music: page credits, the Map key strip, the ticker, and the README.
- Live-view rule: anything that isn't live says so on screen (forecast, model, yesterday's replay, estimate).
- Work on a branch and open a pull request. Push to `main` only when Stephanie says so.
- There's no test suite. At minimum, check that the inline script parses: extract it from `index.html` and run `node --check` on it.
