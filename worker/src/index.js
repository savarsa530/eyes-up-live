// Eyes Up: YouTube proxy (Cloudflare Worker)
// Holds the YouTube Data API key as a secret (YT_KEY) and hands the page only the numbers.
// Every YouTube call is cached, so however often the page (or anyone else) asks, YouTube
// is asked at most once per interval below. That cache is what protects the daily quota.
//
// Routes
//   GET /          health check: { ok, live, routes }
//   GET /audience  { now, sub, live, videoId, t }       now = watching now (null when not live)
//   GET /chat      { live, messages:[{id,name,text,at}], t }  newest last, up to 50
//
// Settings (Worker > Settings > Variables; all optional except the YT_KEY secret)
//   YT_KEY        secret, the YouTube Data API v3 key
//   CHANNEL_ID    default UCHO7H13eWqsDds85cwBDu3Q (Integration Mode, @pinkinfinityonhigh)
//   CHAT          "on" to allow /chat (default off: chat reads cost 5 units each)
//   CHAT_EVERY_S  seconds between chat reads, default 60 (24/7 at 60 s ≈ 7,200 units/day)

const DEFAULT_CHANNEL = 'UCHO7H13eWqsDds85cwBDu3Q';
const ORIGINS = ['https://savarsa530.github.io'];
const LOCAL = /^http:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/;
const TTL = { live: 600, viewers: 60, subs: 900, notLive: 1800 }; // seconds
const YT = 'https://www.googleapis.com/youtube/v3/';

// Per-isolate memory, plus Cloudflare's Cache API underneath so other isolates in the same
// data centre share it. Either layer alone is enough to stop runaway quota use.
const mem = new Map();
async function load(name) {
  const m = mem.get(name);
  if (m) return m;
  try {
    const hit = await caches.default.match(cacheKey(name));
    if (hit) { const v = await hit.json(); mem.set(name, v); return v; }
  } catch (e) {}
  return null;
}
async function save(name, v, ctx) {
  mem.set(name, v);
  try {
    const put = caches.default.put(cacheKey(name), new Response(JSON.stringify(v), {
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'max-age=86400' } }));
    ctx ? ctx.waitUntil(put) : await put;
  } catch (e) {}
}
const cacheKey = name => new Request('https://eyes-up-cache.invalid/' + name);
const fresh = (v, s) => v && Date.now() - v.t < s * 1000;

async function cached(name, seconds, ctx, make) {
  const prev = await load(name);
  if (fresh(prev, seconds)) return prev;
  try {
    const v = { ...(await make(prev)), t: Date.now() };
    await save(name, v, ctx);
    return v;
  } catch (e) {
    if (prev) return { ...prev, stale: true };   // keep showing the last good answer
    throw e;
  }
}

async function yt(env, path) {
  if (!env.YT_KEY) throw new Error('YT_KEY secret is not set');
  const r = await fetch(`${YT}${path}&key=${encodeURIComponent(env.YT_KEY)}`, { headers: { Accept: 'application/json' } });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(j.error?.message || `YouTube ${r.status}`);
  return j;
}

// Find the channel's live video cheaply: the uploads playlist (1 unit) + videos.list (1 unit),
// instead of search.list. Cached 10 min while live, 30 min while not.
async function liveVideo(env, ctx) {
  const ch = env.CHANNEL_ID || DEFAULT_CHANNEL;
  const prev = await load('live');
  const ttl = prev && !prev.videoId ? TTL.notLive : TTL.live;
  return cached('live', ttl, ctx, async () => {
    const uploads = 'UU' + ch.slice(2);
    const pl = await yt(env, `playlistItems?part=contentDetails&maxResults=10&playlistId=${uploads}`);
    const ids = (pl.items || []).map(i => i.contentDetails?.videoId).filter(Boolean);
    if (!ids.length) return { videoId: null, chatId: null };
    const v = await yt(env, `videos?part=liveStreamingDetails,snippet&id=${ids.join(',')}`);
    const on = (v.items || []).find(i => i.snippet?.liveBroadcastContent === 'live'
      || (i.liveStreamingDetails?.actualStartTime && !i.liveStreamingDetails?.actualEndTime));
    return { videoId: on?.id || null, chatId: on?.liveStreamingDetails?.activeLiveChatId || null };
  });
}

async function audience(env, ctx) {
  const live = await liveVideo(env, ctx);
  const ch = env.CHANNEL_ID || DEFAULT_CHANNEL;
  const [viewers, subs] = await Promise.all([
    live.videoId ? cached('viewers', TTL.viewers, ctx, async () => {
      const j = await yt(env, `videos?part=liveStreamingDetails&id=${live.videoId}`);
      const d = j.items?.[0]?.liveStreamingDetails;
      if (d && d.actualEndTime) mem.delete('live');   // stream ended: look again next time
      return { now: d?.concurrentViewers == null ? null : +d.concurrentViewers };
    }) : { now: null },
    cached('subs', TTL.subs, ctx, async () => {
      const j = await yt(env, `channels?part=statistics&id=${ch}`);
      const s = j.items?.[0]?.statistics;
      return { sub: s && !s.hiddenSubscriberCount ? +s.subscriberCount : null };
    }),
  ]);
  return { now: viewers.now, sub: subs.sub, live: !!live.videoId, videoId: live.videoId, t: Date.now() };
}

async function chat(env, ctx) {
  if ((env.CHAT || '').toLowerCase() !== 'on') return { live: false, off: true, messages: [], t: Date.now() };
  const live = await liveVideo(env, ctx);
  if (!live.chatId) return { live: false, messages: [], t: Date.now() };
  const every = Math.max(20, +env.CHAT_EVERY_S || 60);
  return cached('chat', every, ctx, async prev => {
    const same = prev && prev.chatId === live.chatId;
    const token = same && prev.next ? `&pageToken=${encodeURIComponent(prev.next)}` : '';
    const j = await yt(env, `liveChat/messages?part=snippet,authorDetails&maxResults=200&liveChatId=${encodeURIComponent(live.chatId)}${token}`);
    const fresh = (j.items || [])
      .filter(m => m.snippet?.type === 'textMessageEvent')
      .map(m => ({ id: m.id, name: m.authorDetails?.displayName || '', text: m.snippet?.displayMessage || '', at: m.snippet?.publishedAt }));
    const messages = [...(same ? prev.messages : []), ...fresh].slice(-50);
    return { live: true, chatId: live.chatId, next: j.nextPageToken || null, messages };
  }).then(v => ({ live: v.live, messages: v.messages, t: v.t, stale: v.stale || undefined }));
}

function headers(origin) {
  const ok = ORIGINS.includes(origin) || LOCAL.test(origin);
  return {
    'Content-Type': 'application/json; charset=utf-8',
    'Access-Control-Allow-Origin': ok ? origin : ORIGINS[0],
    'Access-Control-Allow-Methods': 'GET, OPTIONS',
    'Cache-Control': 'no-store',
    'Vary': 'Origin',
  };
}
const send = (body, status, h) => new Response(JSON.stringify(body), { status, headers: h });

export default {
  async fetch(req, env, ctx) {
    const h = headers(req.headers.get('Origin') || '');
    if (req.method === 'OPTIONS') return new Response(null, { headers: h });
    if (req.method !== 'GET') return send({ error: 'GET only' }, 405, h);
    const { pathname } = new URL(req.url);
    try {
      if (pathname === '/audience') return send(await audience(env, ctx), 200, h);
      if (pathname === '/chat') return send(await chat(env, ctx), 200, h);
      if (pathname === '/') return send({ ok: true, key: !!env.YT_KEY, chat: (env.CHAT || '') === 'on', routes: ['/audience', '/chat'] }, 200, h);
      return send({ error: 'not found' }, 404, h);
    } catch (e) {
      return send({ error: String(e.message || e) }, 502, h);
    }
  },
};
