# Eyes Up YouTube proxy

A Cloudflare Worker (free plan) that holds the YouTube Data API key as a secret, so the key never appears in the page or this repo. The `#stream` page asks the Worker; the Worker asks YouTube and caches every answer.

| Route | Returns | YouTube calls (max) |
|---|---|---|
| `/` | health check: `{ok, key, chat}` | none |
| `/audience` | `{now, sub, live, videoId}` | viewers 1/min, subscribers 1/15 min, live-video lookup 2 per 10 min |
| `/chat` | last 50 chat messages, newest last | 1 per `CHAT_EVERY_S` (5 units each). Off unless `CHAT = on` |

Quota, 24/7: audience ≈ 1,800 units/day. Chat at 60 s adds ≈ 7,200/day, which leaves little headroom under the 10,000 default, so chat stays off until a feature needs it.

## Setup (dashboard, no command line)
1. Google Cloud → Credentials → Create API key. API restrictions: **YouTube Data API v3** only. Application restrictions: **None** (the secret protects it; website restrictions don't apply to a server). Delete the old key that was pasted in chat.
2. Cloudflare → Workers & Pages → Create → Hello World → name it `eyes-up-youtube` → Deploy.
3. Edit code → replace everything with `src/index.js` → Deploy.
4. Settings → Variables and Secrets → Add → type **Secret**, name `YT_KEY`, value = the new key → Deploy.
5. Open `https://eyes-up-youtube.<your-subdomain>.workers.dev/`: it should say `"key": true`. Then `/audience` should show the numbers.
6. Put that URL in `YT.proxy` in `index.html`.

## Timed starts for the GitHub Actions
GitHub's own schedules drop most runs (Nov 29–Dec 2: Stream watch ran 5 times out of ~290, Cloud loop 6 of ~145). So the Worker keeps time with a Cron Trigger (`[triggers]` in `wrangler.toml`, every 15 min) and asks GitHub to start the workflows, the same as pressing **Run workflow**:

| UTC | Starts |
|---|---|
| :05, :35 | Cloud loop, Stream watch* |
| :20, :50 | Stream watch* |
| 00:05, 06:05, 12:05, 18:05 | also Update live data |

\* Stream watch is **paused** until the stream runs on its own: `STREAM_WATCH = "off"` in `wrangler.toml`, and the workflow itself is disabled on GitHub (Actions → Stream watch → ⋯ → Disable workflow). To turn it on, do both: set `STREAM_WATCH = "on"` and deploy, and press **Enable workflow** on GitHub.

The workflows keep their own cron lines as a backup. Their concurrency groups queue any overlap, so a double start does no harm.

**Token (one time, plus once a year):**
1. GitHub → Settings → Developer settings → Personal access tokens → **Fine-grained tokens** → Generate new token.
2. Name `eyes-up-worker`. Expiration: up to a year (set yourself a reminder). Repository access: **Only select repositories** → `eyes-up-live`.
3. Permissions → Repository permissions → **Actions: Read and write**. Nothing else (Metadata: read is added automatically).
4. Generate, copy it, and run `npx wrangler secret put GH_TOKEN` from `worker/` and paste it there. Never into chat or a file.
5. Check: the Worker's `/` should say `"gh": true`. In the Actions tab, runs started this way show **workflow_dispatch** as the trigger. Cloudflare → the Worker → Logs shows `started …` or `FAILED …` for each tick.

When the token expires, the starts fail with `GitHub 401` in the Worker's logs and the page's freshness tags start counting up. Make a new token and run step 4 again.

With the command line instead: `npx wrangler deploy`, then `npx wrangler secret put YT_KEY`.
