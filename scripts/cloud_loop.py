"""Build the 24-hour cloud loop for the map's "Clouds" view, one whole-globe frame per hour.

Runs every 30 minutes in GitHub Actions (.github/workflows/cloud-loop.yml). For each of the last
24 whole hours it takes the infrared pictures at exactly that hour:
  - NASA GIBS: GOES-East, GOES-West and Himawari (the Americas, the Pacific, East Asia, Australia)
  - NOAA GMGSI hourly mosaic (Europe, Africa, the Middle East, India; it includes Meteosat)
Near the poles, where no satellite sees well, the loop shows nothing (the page dims it). It used to fill them
from one weather-model snapshot, which then sat still in every frame; a loop should only show what changed.
and blends them exactly the way the page's live layer does (same GEO_WARM / GEO_COLD, edge fades,
GAP_T). The result is one small transparent PNG per hour, white where there's cloud.

Past hours don't change, so a frame made earlier with every source is copied, not rebuilt: each run
normally fetches only the newest hour. The loop ends at the newest hour that has every source;
older hours with a source missing leave that region empty, and the frame says so.

The same run also keeps:
  - gap-clouds.png / .json: the newest NOAA mosaic, for the page's live cloud layer (#page)
    (this used to be the separate hourly "Gap clouds" job, see gap_clouds.py)
  - sats.tle / sats.json: CelesTrak orbits for the "Satellites" view, refreshed every 6 hours
    (CelesTrak asks for no more than one download of a group every 2 hours)

Usage: python scripts/cloud_loop.py OUT_DIR [PREVIOUS_DIR]
  PREVIOUS_DIR is a checkout of the last run's `sat` branch (may be missing or empty).
Needs: numpy, netCDF4, Pillow.
"""
import io
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.request
from datetime import datetime, timedelta, timezone

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import gap_clouds  # noqa: E402  (NOAA download + regrid, shared with the old hourly job)

HOURS = 24
# Frame format. Frames from a previous run with an older version are rebuilt, not copied
# (v2: no weather model near the poles).
FRAME_V = 2
W, H = 1440, 720                      # 0.25° a pixel, top = 90°N, left = 180°W (same as the page)
GIBS = "https://gibs.earthdata.nasa.gov"
UA = {"User-Agent": "eyes-up-live cloud loop (github.com/savarsa530/eyes-up-live)"}
REPO = os.path.join(os.path.dirname(__file__), "..")

# Must match index.html (GEO_SATS, GEO_FULL, GEO_EDGE, GEO_WARM, GEO_COLD, GAP_T).
GEO_SATS = [("goes-east", "GOES-East", "GOES-East_ABI_Band13_Clean_Infrared", -75.2),
            ("goes-west", "GOES-West", "GOES-West_ABI_Band13_Clean_Infrared", -137.2),
            ("himawari", "Himawari", "Himawari_AHI_Band13_Clean_Infrared", 140.7)]
GEO_FULL, GEO_EDGE = 60, 74
GEO_WARM, GEO_COLD = 6, -35
GAP_T = [[40, 35], [60, 26], [80, 14], [100, 4], [120, -5], [140, -14], [160, -24], [180, -36], [200, -54], [210, -62], [255, -90]]
SAT_RGB, MODEL_RGB = (232, 238, 246), (207, 214, 226)

LAT = (90 - (np.arange(H) + .5) * 180 / H)[:, None] * np.ones((1, W))
LON = np.ones((H, 1)) * (-180 + (np.arange(W) + .5) * 360 / W)[None, :]

# Satellites view: the ~160 brightest (CelesTrak "visual"), the Chinese space station, Hubble, and a sample of Starlink.
CELESTRAK = "https://celestrak.org/NORAD/elements/gp.php"
SAT_GROUPS = [("visual", "GROUP=visual"), ("css", "CATNR=48274"), ("hst", "CATNR=20580"), ("starlink", "GROUP=starlink")]
STARLINK_EVERY = 6                    # keep 1 Starlink in 6: enough to show the shells without slowing the page
SATS_MAX_AGE = 6 * 3600
# A frame with a source missing is rebuilt each run (the source may have caught up), but only while its hour is
# this recent. After that it's kept as it is, so a satellite that's down for a day doesn't mean re-downloading
# five hours of pictures every 30 minutes. NASA and NOAA normally post within ~1.5 hours.
RETRY_HOURS = 2


def get(url, timeout=90):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


# ---- NASA GIBS ----
def colormap():
    """colour -> °C, from GIBS's published colour map (as geoColormap in the page)."""
    t = get(GIBS + "/colormaps/v1.3/Clean_Longwave_Infrared_Window_Band.xml").decode("utf-8")
    exact, grey = {}, np.full(256, np.nan)
    for m in re.finditer(r'rgb="(\d+),(\d+),(\d+)" transparent="false" sourceValue="\(([-\d.]+),([-\d.]+)\]"', t):
        r, g, b, c = int(m[1]), int(m[2]), int(m[3]), (float(m[4]) + float(m[5])) / 2
        exact[r << 16 | g << 8 | b] = c
        if r == g == b and c > -20:
            grey[r] = c
    if len(exact) < 100:
        raise RuntimeError("GIBS colour map looks wrong")
    last = np.nan
    for i in range(256):
        if not np.isnan(grey[i]):
            last = grey[i]
        elif not np.isnan(last):
            grey[i] = last
    grey[np.isnan(grey)] = -80
    return exact, grey


def gibs_cloud(layer, t, cmap):
    """Cloud 0..1 for one satellite at time t, or -1 outside its view. None if GIBS has nothing there yet."""
    url = (f"{GIBS}/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS={layer}"
           f"&CRS=EPSG:4326&BBOX=-90,-180,90,180&WIDTH={W}&HEIGHT={H}&FORMAT=image/png&TRANSPARENT=TRUE&TIME={iso(t)}")
    try:
        px = np.asarray(Image.open(io.BytesIO(get(url))).convert("RGBA"), dtype=np.int32)
    except Exception as e:
        print(f"  {layer} {iso(t)}: {e}", file=sys.stderr)
        return None
    seen = px[..., 3] >= 128
    if seen.mean() < .1:              # a time GIBS hasn't drawn comes back as an empty picture
        return None
    exact, grey = cmap
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    is_grey = (abs(r - g) < 4) & (abs(g - b) < 4)
    temp = grey[g.clip(0, 255)]
    key = r << 16 | g << 8 | b
    col = seen & ~is_grey
    if col.any():
        uk, inv = np.unique(key[col], return_inverse=True)
        temp[col] = np.array([exact.get(int(k), -40.0) for k in uk])[inv]   # resampled in-between colours: cold
    c = ((GEO_WARM - temp) / (GEO_WARM - GEO_COLD)).clip(0, 1)
    c[~seen] = -1
    return c


def geo_weight(slon):
    d = np.degrees(np.arccos(np.clip(np.cos(np.radians(LAT)) * np.cos(np.radians(LON - slon)), -1, 1)))
    return ((GEO_EDGE - d) / (GEO_EDGE - GEO_FULL)).clip(0, 1)


# ---- NOAA GMGSI ----
def gmgsi_key(t):
    prefix = t.strftime("GMGSI_LW/%Y/%m/%d/%H/")
    xml = get(f"{gap_clouds.BUCKET}/?list-type=2&prefix={prefix}").decode("utf-8")
    keys = sorted(k for k in re.findall(r"<Key>([^<]+\.nc)</Key>", xml) if "GLOBCOMPLIR" in k)
    return keys[0] if keys else None


def gmgsi(t):
    """(mean 0..255 grid, have mask, key) for the mosaic of hour t, or None."""
    try:
        key = gmgsi_key(t)
        if not key:
            return None
        with tempfile.NamedTemporaryFile(suffix=".nc") as f:
            f.write(get(f"{gap_clouds.BUCKET}/{key}", timeout=300))
            f.flush()
            mean, have, _ = gap_clouds.regrid(f.name)
        return (mean, have, key) if have.mean() > .6 else None
    except Exception as e:
        print(f"  GMGSI {iso(t)}: {e}", file=sys.stderr)
        return None


def gap_cloud(mean, have):
    v = np.asarray(GAP_T, dtype=float)
    temp = np.interp(mean, v[:, 0], v[:, 1])
    c = ((GEO_WARM - temp) / (GEO_WARM - GEO_COLD)).clip(0, 1)
    c[~have] = -1
    return c


# ---- Open-Meteo model (data/clouds.json), as cloudAt in the page ----
def model_cloud():
    try:
        with open(os.path.join(REPO, "data", "clouds.json"), encoding="utf-8") as f:
            c = json.load(f)
    except Exception as e:
        print(f"  model: {e}", file=sys.stderr)
        return None, None
    rows, cols, step = c["rows"], c["cols"], c["step"]
    g = np.asarray(c["v"], dtype=float).reshape(rows, cols)
    fy = ((LAT[:, 0] - c["lat0"]) / step).clip(0, rows - 1)
    y1 = np.minimum(rows - 2, np.floor(fy)).astype(int)
    ty = fy - y1
    fx = ((LON[0] - c["lon0"]) / step) % cols
    x1 = np.floor(fx).astype(int)
    tx = fx - x1

    def cr(a, b, c_, d, t):
        return b + .5 * t * (c_ - a + t * (2 * a - 5 * b + 4 * c_ - d + t * (3 * (b - c_) + d - a)))

    def v(yy, xx):
        return g[np.clip(yy, 0, rows - 1)[:, None], (xx % cols)[None, :]]

    row = lambda dy: cr(v(y1 + dy, x1 - 1), v(y1 + dy, x1), v(y1 + dy, x1 + 1), v(y1 + dy, x1 + 2), tx[None, :])
    val = cr(row(-1), row(0), row(1), row(2), ty[:, None]).clip(0, 100) / 100
    return soften(val, 6), c.get("updated")


def soften(a, r):
    """Blur with two passes of a (2r+1) box, wrapping east-west (the page blurs its model veil the same way)."""
    for _ in range(2):
        p = np.concatenate([a[:, -r:], a, a[:, :r]], axis=1)
        c = np.cumsum(np.pad(p, ((0, 0), (1, 0))), axis=1)
        a = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
        p = np.pad(a, ((r, r), (0, 0)), mode="edge")
        c = np.cumsum(np.pad(p, ((1, 0), (0, 0))), axis=0)
        a = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
    return a


# ---- One frame ----
def blend(sats, gap, model):
    """RGBA picture: satellites where they see well, NOAA's mosaic for the rest, the model where neither reaches."""
    sw = np.zeros((H, W))
    sc = np.zeros((H, W))
    wmax = np.zeros((H, W))
    for slon, c in sats:
        w = geo_weight(slon) * (c >= 0)
        sw += w
        sc += w * np.maximum(c, 0)
        wmax = np.maximum(wmax, w)
    alpha = lambda cl: np.minimum(.62, np.power(cl, 1.15) * .7)
    a_sat = np.where(sw > 0, wmax * alpha(sc / np.maximum(sw, 1e-9)), 0)
    if gap is not None:
        # NOAA's mosaic stops at about 72.7°: fade it out over the last few degrees so there's no hard line
        edge = ((72.5 - np.abs(LAT)) / 3).clip(0, 1)
        wg = np.where(gap >= 0, 1 - wmax, 0) * edge
        a_sat = a_sat + wg * alpha(np.maximum(gap, 0))
    else:
        wg = 0
    cover = np.minimum(1, wmax + wg)
    a_mod = np.zeros((H, W))
    if model is not None:
        a_mod = np.minimum(.3, np.maximum(0, (model - .5) / .5) * .34) * (1 - cover)
    a = (a_sat + a_mod).clip(0, 1)
    f = np.where(a > 0, a_sat / np.maximum(a, 1e-9), 1)[..., None]
    rgb = f * np.array(SAT_RGB) + (1 - f) * np.array(MODEL_RGB)
    out = np.dstack([np.round(rgb).astype("uint8"), np.round(a * 255).astype("uint8")])
    out[out[..., 3] == 0, :3] = 0      # transparent pixels compress better as black
    return out


def build_hour(t, cmap, model, gm=None):
    """Make one frame. Returns (rgba, info) or None if no source at all."""
    sats, have = [], []
    for sid, name, layer, slon in GEO_SATS:
        c = gibs_cloud(layer, t, cmap)
        if c is not None:
            sats.append((slon, c))
            have.append(name)
    gm = gm or gmgsi(t)
    gap = gap_cloud(gm[0], gm[1]) if gm else None
    if gap is not None:
        have.append("NOAA mosaic")
    if not have:
        return None
    missing = [n for _, n, _, _ in GEO_SATS if n not in have] + ([] if gap is not None else ["NOAA mosaic"])
    return blend(sats, gap, model), {"sources": have, "missing": missing}, gm


# ---- Satellites view: CelesTrak orbits ----
def refresh_sats(out, prev):
    """Copy last run's orbits, or fetch new ones if they're over 6 hours old. Failures keep the old file."""
    old = None
    if prev and os.path.exists(os.path.join(prev, "sats.json")):
        try:
            with open(os.path.join(prev, "sats.json"), encoding="utf-8") as f:
                old = json.load(f)
        except Exception:
            old = None
    now = datetime.now(timezone.utc)
    if old and (now - datetime.fromisoformat(old["updated"].replace("Z", "+00:00"))).total_seconds() < SATS_MAX_AGE:
        for n in ("sats.tle", "sats.json"):
            shutil.copy(os.path.join(prev, n), os.path.join(out, n))
        return "orbits kept (%s)" % old["updated"]
    try:
        seen, blocks, counts = set(), [], {}
        for tag, q in SAT_GROUPS:
            lines = [l.rstrip() for l in get(f"{CELESTRAK}?{q}&FORMAT=TLE", timeout=120).decode("utf-8").strip().splitlines()]
            n = 0
            for i in range(0, len(lines) - 2, 3):
                name, l1, l2 = lines[i].strip(), lines[i + 1], lines[i + 2]
                if not (l1.startswith("1 ") and l2.startswith("2 ")):
                    continue
                cat = l1[2:7].strip()
                if cat in seen:
                    continue
                if tag == "starlink":
                    if int(cat) % STARLINK_EVERY:
                        continue
                seen.add(cat)
                blocks.append(f"{name}\n{l1}\n{l2}")
                counts[tag] = counts.get(tag, 0) + 1
                n += 1
            if tag == "visual" and n < 50:
                raise RuntimeError("only %d bright satellites" % n)
        with open(os.path.join(out, "sats.tle"), "w", encoding="utf-8") as f:
            f.write("\n".join(blocks) + "\n")
        meta = {"updated": iso(now), "counts": counts, "starlink_every": STARLINK_EVERY,
                "source": "CelesTrak (celestrak.org) general perturbations orbit data"}
        with open(os.path.join(out, "sats.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f)
        return "orbits fetched: %s" % counts
    except Exception as e:
        print("  CelesTrak: %s" % e, file=sys.stderr)
        if old:
            for n in ("sats.tle", "sats.json"):
                shutil.copy(os.path.join(prev, n), os.path.join(out, n))
            return "orbits kept after an error (%s)" % old["updated"]
        return "no orbits"


def main(out, prev=None):
    os.makedirs(out, exist_ok=True)
    prev_loop = {}
    if prev and os.path.exists(os.path.join(prev, "cloud-loop.json")):
        try:
            with open(os.path.join(prev, "cloud-loop.json"), encoding="utf-8") as f:
                prev_loop = {fr["t"]: fr for fr in json.load(f).get("frames", [])}
        except Exception as e:
            print("  previous loop unreadable: %s" % e, file=sys.stderr)
    cmap = colormap()
    model, model_time = None, None    # see the docstring: no model in the loop
    clock = datetime.now(timezone.utc)
    now = clock.replace(minute=0, second=0, microsecond=0)

    def have_prev(p):
        return p and p.get("v") == FRAME_V and os.path.exists(os.path.join(prev, p["file"]))

    def settled(t, p):
        """A previous frame to copy as it is: complete, or too old to be worth retrying."""
        return have_prev(p) and (not p["missing"] or clock - t > timedelta(hours=RETRY_HOURS))

    # The newest hour. Newest first, looking back 4 hours:
    #   - complete last run: that's the end
    #   - incomplete and past retrying (in last run's loop, or built now and older than RETRY_HOURS): use it as it is,
    #     so a satellite that's down doesn't stop the loop; the model fills that region and the frame says so
    #   - otherwise build it: complete is the end; incomplete and still recent, try an older hour (and this one next run)
    end, made, gm_end, fallback = None, {}, None, None
    for back in range(0, 5):
        t = now - timedelta(hours=back)
        p = prev_loop.get(iso(t))
        if have_prev(p) and not p["missing"]:
            end = t
            break
        if settled(t, p):
            end = t
            print(f"  {iso(t)}: ending here as it is (missing {', '.join(p['missing'])}; past retrying)")
            break
        if not gmgsi_key(t):            # cheap check first: NOAA posts ~35 min after the hour
            continue
        r = build_hour(t, cmap, model)
        if r and (not r[1]["missing"] or clock - t > timedelta(hours=RETRY_HOURS)):
            end, made[iso(t)], gm_end = t, r, r[2]
            if r[1]["missing"]:
                print(f"  {iso(t)}: ending here with {', '.join(r[1]['missing'])} missing (past retrying)")
            break
        if r and fallback is None:
            fallback = (t, r)
        print(f"  {iso(t)}: not complete yet ({r[1]['missing'] if r else 'nothing'})")
    if end is None and fallback:        # nothing better within 4 hours: the newest hour that has something
        end, r = fallback
        made[iso(end)], gm_end = r, r[2]
        print(f"  no complete hour in the last 4 hours; ending at {iso(end)} with sources missing")
    if end is None:
        raise RuntimeError("no usable hour in the last 4 hours")

    frames = []
    for k in range(HOURS - 1, -1, -1):
        t = end - timedelta(hours=k)
        key, name = iso(t), t.strftime("loop-%Y%m%dT%HZ.png")
        p = prev_loop.get(key)
        if key not in made and settled(t, p):
            shutil.copy(os.path.join(prev, p["file"]), os.path.join(out, name))
            frames.append({**p, "file": name})
            print(f"  {key}: kept" + (f" (still missing {', '.join(p['missing'])}; past retrying)" if p["missing"] else ""))
            continue
        r = made.get(key) or build_hour(t, cmap, model)
        if not r:
            print(f"  {key}: no source at all, skipped")
            continue
        rgba, info, _ = r
        Image.fromarray(rgba, "RGBA").save(os.path.join(out, name), optimize=True)
        frames.append({"t": key, "file": name, "made": iso(datetime.now(timezone.utc)), "v": FRAME_V, **info})
        print(f"  {key}: made from {', '.join(info['sources'])}" + (f"; missing {', '.join(info['missing'])}" if info["missing"] else ""))
    if len(frames) < 2:
        raise RuntimeError("only %d frames" % len(frames))
    meta = {"made": iso(datetime.now(timezone.utc)), "end": iso(end), "hours": HOURS, "frames": frames,
            "model": model_time,
            "source": "NASA GIBS infrared (GOES-East, GOES-West: NOAA; Himawari: JMA), NOAA/NESDIS GMGSI mosaic "
                      "(incl. EUMETSAT Meteosat); nothing near the poles; blended by Eyes Up"}
    prev_meta = None
    if prev_loop:
        with open(os.path.join(prev, "cloud-loop.json"), encoding="utf-8") as f:
            prev_meta = json.load(f)
    if prev_meta and prev_meta.get("end") == meta["end"] and prev_meta.get("frames") == frames:
        meta = prev_meta                # same frames as last run: keep its file as it was, so nothing looks new
    with open(os.path.join(out, "cloud-loop.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=0)

    # The page's live cloud layer (#page) reads the newest NOAA mosaic on its own.
    # If the last run already saved the mosaic for this same hour, copy it instead of downloading 7 MB again.
    prev_gap = None
    if prev and os.path.exists(os.path.join(prev, "gap-clouds.json")) and os.path.exists(os.path.join(prev, "gap-clouds.png")):
        try:
            with open(os.path.join(prev, "gap-clouds.json"), encoding="utf-8") as f:
                prev_gap = json.load(f)
        except Exception:
            prev_gap = None
    gm, gap_kept = gm_end, False
    if not gm and prev_gap and prev_gap.get("time", "")[:13] == iso(end)[:13]:
        for n in ("gap-clouds.png", "gap-clouds.json"):
            shutil.copy(os.path.join(prev, n), os.path.join(out, n))
        gap_kept = True
        print(f"  NOAA mosaic for {iso(end)}: kept")
    elif not gm:
        gm = gmgsi(end)
    if gap_kept:
        pass
    elif gm:
        mean, have, gkey = gm
        la = np.dstack([np.round(mean).clip(0, 255).astype("uint8"), np.where(have, 255, 0).astype("uint8")])
        Image.fromarray(la, "LA").save(os.path.join(out, "gap-clouds.png"), optimize=True)
        m = re.search(r"_s(\d{12})", gkey)
        gtime = datetime.strptime(m[1], "%Y%m%d%H%M").replace(tzinfo=timezone.utc) if m else end
        with open(os.path.join(out, "gap-clouds.json"), "w", encoding="utf-8") as f:
            json.dump({"time": iso(gtime), "file": gkey, "made": meta["made"],
                       "source": "NOAA/NESDIS GMGSI longwave infrared (GOES-East, GOES-West, Meteosat-10, Meteosat-9, "
                                 "Himawari-9), averaged to 0.25 degrees by Eyes Up"}, f)
    elif prev and os.path.exists(os.path.join(prev, "gap-clouds.png")):
        for n in ("gap-clouds.png", "gap-clouds.json"):
            shutil.copy(os.path.join(prev, n), os.path.join(out, n))

    print(refresh_sats(out, prev))
    return "loop of %d hours to %s" % (len(frames), meta["end"])


if __name__ == "__main__":
    print(main(sys.argv[1] if len(sys.argv) > 1 else "sat-out", sys.argv[2] if len(sys.argv) > 2 else None))
