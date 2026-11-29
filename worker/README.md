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

With the command line instead: `npx wrangler deploy`, then `npx wrangler secret put YT_KEY`.
