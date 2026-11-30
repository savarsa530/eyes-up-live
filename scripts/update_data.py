"""Fetch the slow-changing live data for Eyes Up and save it under data/.

Runs on a schedule in GitHub Actions (see .github/workflows/data.yml), so every
viewer's page reads these small files instead of each one asking the sources.
  - data/clouds.json     cloud cover now, Open-Meteo weather model, 6 degree grid
  - data/meteors.json    meteors from the latest full day of Global Meteor Network data,
                         plus GMN's shower names and 24-hour activity forecast (CC BY 4.0)
  - data/iss.tle         the space station's current orbit elements, CelesTrak
Each source is fetched on its own: if one fails, the others still update and
the old file for the failed one is left as it was.
"""
import json
import re
import html as htmllib
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

OUT = os.path.join(os.path.dirname(__file__), "..", "data")
UA = {"User-Agent": "eyes-up-live data updater (github.com/savarsa530/eyes-up-live)"}


def get(url, timeout=60):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")


def save(name, text):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        f.write(text)


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def clouds():
    # 1,440 points. Open-Meteo's free tier allows 600 locations a minute and 10,000 a day,
    # so requests are spaced out, and 4 runs a day use about 5,800.
    step, lat0, lat1, lon0 = 6, -60, 78, -180
    lats = list(range(lat0, lat1 + 1, step))
    lons = list(range(lon0, 180, step))
    pts = [(la, lo) for la in lats for lo in lons]
    vals = []
    for i in range(0, len(pts), 120):
        if i:
            time.sleep(15)
        chunk = pts[i:i + 120]
        url = ("https://api.open-meteo.com/v1/forecast?current=cloud_cover"
               "&latitude=" + ",".join(str(p[0]) for p in chunk) +
               "&longitude=" + ",".join(str(p[1]) for p in chunk))
        data = json.loads(get(url))
        if isinstance(data, dict):
            data = [data]
        if len(data) != len(chunk):
            raise ValueError("Open-Meteo returned %d points, expected %d" % (len(data), len(chunk)))
        for d in data:
            v = d.get("current", {}).get("cloud_cover")
            vals.append(None if v is None else round(float(v)))
    if sum(v is None for v in vals) > len(vals) // 4:
        raise ValueError("too many missing cloud values")
    out = {"updated": now_iso(), "source": "Open-Meteo weather model, current cloud cover (%)",
           "step": step, "lat0": lat0, "lon0": lon0, "rows": len(lats), "cols": len(lons),
           "v": [0 if v is None else v for v in vals]}
    save("clouds.json", json.dumps(out, separators=(",", ":")))
    return "%d points" % len(vals)


GMN = "https://globalmeteornetwork.org"
# Shower names GMN's operational table may not list. Everything else comes from GMN's own table.
EXTRA_NAMES = {"NOO": "November Orionids", "ORS": "Southern chi Orionids", "ORN": "Northern chi Orionids",
               "DAD": "December alpha Draconids"}


def gmn_flux():
    """Shower names and the predicted visual ZHR for the next 24 hours, from GMN's flux page."""
    page = get(GMN + "/flux/")
    names = {}
    for code, name in re.findall(r"<td>\s*\d+\s*</td>\s*<td>\s*([A-Z]{3})\s*</td>\s*<td>\s*([^<]+?)\s*</td>", page):
        names[code] = htmllib.unescape(name)
    active = []
    for code, name in re.findall(r"<h2>#\d+\s+([A-Z]{3})\s+-\s+([^<]+)</h2>", page):
        if code not in [a[0] for a in active]:
            active.append([code, htmllib.unescape(name.strip())])
    zhr = None
    m = re.search(r"in the next 24 hrs.*?</tspan></tspan>\s*(\d+)\s*<tspan", page, re.S)
    if m:
        zhr = int(m.group(1))
    return names, active, zhr


# Regions the stream's Meteors view zooms into, one at a time: where GMN has enough cameras for a fair picture.
# west, east, south, north (degrees). Keep these in step with MET_REGIONS in index.html.
METEOR_REGIONS = {"na": (-128, -60, 22, 56), "eu": (-12, 35, 34, 62), "anz": (110, 180, -50, -10)}
PER_REGION = 500
# A camera counts as "here" for the coverage shading if it caught a meteor within this many days. The camera-site list
# also holds retired cameras, so being listed isn't enough. History lives in data/cameras-seen.json.
RECENT_DAYS = 14
KEEP_DAYS = 60  # brightest meteors kept per region, so a zoomed region isn't thinned out by the global cut


def meteor_region(la, lo):
    for k, (w, e, s, n) in METEOR_REGIONS.items():
        if w <= lo <= e and s <= la <= n:
            return k
    return None


def seen_recently(active, day):
    """Remember the last day each camera caught a meteor; return the cameras seen in the last RECENT_DAYS days."""
    path, seen = os.path.join(OUT, "cameras-seen.json"), {}
    try:
        with open(path, encoding="utf-8") as f:
            seen = json.load(f).get("seen", {})
    except (OSError, ValueError):
        pass
    for c in active:
        if seen.get(c, "") < day:
            seen[c] = day
    d = datetime.fromisoformat(day)
    age = lambda v: (d - datetime.fromisoformat(v)).days
    seen = {c: v for c, v in sorted(seen.items()) if age(v) <= KEEP_DAYS}
    save("cameras-seen.json", json.dumps({"updated": now_iso(), "note": "last day each GMN camera caught a meteor",
                                          "seen": seen}, separators=(",", ":")))
    return sorted(c for c, v in seen.items() if age(v) <= RECENT_DAYS)


def meteors():
    text = get(GMN + "/data/traj_summary_data/daily/traj_summary_yesterday.txt", timeout=120)
    rows, stations = [], set()
    for line in re.split(r"\r\n|\r|\n", text):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        r = [c.strip() for c in line.split(";")]
        if len(r) < 86:
            continue
        try:
            rows.append({"t": r[2][:19].replace(" ", "T") + "Z", "code": r[4] if r[3] != "-1" else "",
                         "la": float(r[63]), "lo": float(r[65]), "la2": float(r[69]), "lo2": float(r[71]),
                         "mag": float(r[76]), "v": float(r[59]), "st": [x for x in r[85].split(",") if x]})
        except ValueError:
            continue
        m = rows[-1]
        # drop solver failures: impossible brightness, faster than the ~72.8 km/s physical limit, or a position at 0,0
        if not (-15 < m["mag"] < 9 and 9 < m["v"] < 73 and abs(m["la"]) <= 90 and abs(m["la2"]) <= 90
                and not (abs(m["la"]) < .5 and abs(m["lo"]) < .5)):
            rows.pop()
            continue
        stations.update(m["st"])
        m["reg"] = meteor_region(m["la"], m["lo"])
    if len(rows) < 50:
        raise ValueError("only %d meteors parsed" % len(rows))
    try:
        names, active, zhr = gmn_flux()
    except Exception as e:  # the forecast is a bonus; the meteors still save
        print("flux page skipped: %s" % e, file=sys.stderr)
        names, active, zhr = {}, [], None
    names = {**EXTRA_NAMES, **names}
    counts = {}
    for m in rows:
        if m["code"]:
            counts[m["code"]] = counts.get(m["code"], 0) + 1
    showers = [{"code": c, "name": names.get(c, ""), "n": n} for c, n in sorted(counts.items(), key=lambda x: -x[1])[:8]]
    bright = sorted(rows, key=lambda m: m["mag"])
    fast = max(rows, key=lambda m: m["v"])
    # brightest 900 for the map, plus the brightest PER_REGION in each zoom region; all of them are counted
    keep_ids = {id(m) for m in bright[:900]}
    regions = {}
    for k in METEOR_REGIONS:
        rs = [m for m in bright if m["reg"] == k]
        keep_ids.update(id(m) for m in rs[:PER_REGION])
        rc = {}
        for m in rs:
            if m["code"]:
                rc[m["code"]] = rc.get(m["code"], 0) + 1
        regions[k] = {"count": len(rs), "stations": len({x for m in rs for x in m["st"]}),
                      "shower_count": sum(rc.values()),
                      "showers": [{"code": c, "name": names.get(c, ""), "n": n} for c, n in sorted(rc.items(), key=lambda x: -x[1])[:3]],
                      "brightest": {kk: rs[0][kk] for kk in ("t", "code", "mag")} if rs else None}
    keep = [m for m in bright if id(m) in keep_ids]
    times = sorted(m["t"] for m in rows)
    t0 = datetime.fromisoformat(times[0][:19])
    out = {"updated": now_iso(),
           "source": "Global Meteor Network (globalmeteornetwork.org), CC BY 4.0",
           "from": times[0], "to": times[-1], "count": len(rows),
           "shower_count": sum(counts.values()), "stations": len(stations),
           "showers": showers, "active": active, "zhr24": zhr,
           "brightest": {k: bright[0][k] for k in ("t", "code", "la", "lo", "mag")},
           "fastest": {k: fast[k] for k in ("t", "code", "v")},
           "regions": regions,
           # cameras that caught at least one meteor in this day (for the Meteors view's coverage shading)
           "active": sorted(stations),
           # each meteor: start lat, lon, end lat, lon, magnitude, shower code, seconds after "from" (for the replay)
           "m": [[round(m["la"], 2), round(m["lo"], 2), round(m["la2"], 2), round(m["lo2"], 2), m["mag"], m["code"],
                  int((datetime.fromisoformat(m["t"][:19]) - t0).total_seconds())] for m in keep]}
    out["recent"], out["recent_days"] = seen_recently(stations, times[-1][:10]), RECENT_DAYS
    save("meteors.json", json.dumps(out, separators=(",", ":")))
    return "%d meteors from %d cameras, %d in showers, ZHR forecast %s" % (len(rows), len(stations), out["shower_count"], zhr)


# GMN camera sites, from Tammo Jan Dijkema's Meteor Map (github.com/tammojan/meteormap, GPL-3.0), which takes them
# from GMN's server and moves each one by a random ~2 km for the hosts' privacy. We round further, to 0.1° (~10 km).
CAMERA_SITES = "https://raw.githubusercontent.com/tammojan/meteormap/master/rms-sites.json"


def cameras():
    sites = json.loads(get(CAMERA_SITES))
    out = []
    for f in sites:
        try:
            lon, lat = f["geometry"]["coordinates"][:2]
            ids = [x.strip() for x in f["properties"]["id"].split(",") if x.strip()]
        except (KeyError, TypeError, ValueError):
            continue
        if ids and -90 <= lat <= 90 and -180 <= lon <= 180:
            out.append([round(lat, 1), round(lon, 1), ids])
    if len(out) < 200:
        raise ValueError("only %d camera sites" % len(out))
    save("cameras.json", json.dumps({"updated": now_iso(), "source": "Meteor Map by Tammo Jan Dijkema "
          "(github.com/tammojan/meteormap, GPL-3.0), GMN camera sites with locations blurred; rounded to 0.1 degrees",
          "sites": out}, separators=(",", ":")))
    return "%d camera sites, %d cameras" % (len(out), sum(len(x[2]) for x in out))


def iss():
    text = get("https://celestrak.org/NORAD/elements/gp.php?CATNR=25544&FORMAT=TLE")
    lines = [l.rstrip() for l in text.strip().splitlines()]
    if len(lines) < 3 or not lines[1].startswith("1 ") or not lines[2].startswith("2 "):
        raise ValueError("unexpected TLE: %r" % text[:120])
    save("iss.tle", "\n".join(lines[:3]) + "\n")
    return lines[0].strip()


if __name__ == "__main__":
    failed = 0
    for job in (clouds, meteors, cameras, iss):
        try:
            print("%s: %s" % (job.__name__, job()))
        except Exception as e:  # keep going; the old file stays in place
            failed += 1
            print("%s FAILED: %s" % (job.__name__, e), file=sys.stderr)
    sys.exit(1 if failed == 4 else 0)
