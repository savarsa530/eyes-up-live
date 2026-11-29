"""Fetch the slow-changing live data for Eyes Up and save it under data/.

Runs on a schedule in GitHub Actions (see .github/workflows/data.yml), so every
viewer's page reads these small files instead of each one asking the sources.
  - data/clouds.json     cloud cover now, Open-Meteo weather model, 6 degree grid
  - data/fireballs.json  latest fireballs logged by NASA/JPL (reports lag by weeks)
  - data/iss.tle         the space station's current orbit elements, CelesTrak
Each source is fetched on its own: if one fails, the others still update and
the old file for the failed one is left as it was.
"""
import json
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


def fireballs():
    data = json.loads(get("https://ssd-api.jpl.nasa.gov/fireball.api?limit=12&req-loc=true"))
    f = data["fields"]
    rows = []
    for r in data.get("data", []):
        d = dict(zip(f, r))
        lat = float(d["lat"]) * (-1 if d["lat-dir"] == "S" else 1)
        lon = float(d["lon"]) * (-1 if d["lon-dir"] == "W" else 1)
        rows.append({"date": d["date"].replace(" ", "T") + "Z", "lat": lat, "lon": lon,
                     "energy": d.get("impact-e")})
    if not rows:
        raise ValueError("no fireballs returned")
    out = {"updated": now_iso(), "source": "NASA/JPL CNEOS fireball and bolide reports", "fireballs": rows}
    save("fireballs.json", json.dumps(out, indent=1))
    return "%d fireballs, newest %s" % (len(rows), rows[0]["date"])


def iss():
    text = get("https://celestrak.org/NORAD/elements/gp.php?CATNR=25544&FORMAT=TLE")
    lines = [l.rstrip() for l in text.strip().splitlines()]
    if len(lines) < 3 or not lines[1].startswith("1 ") or not lines[2].startswith("2 "):
        raise ValueError("unexpected TLE: %r" % text[:120])
    save("iss.tle", "\n".join(lines[:3]) + "\n")
    return lines[0].strip()


if __name__ == "__main__":
    failed = 0
    for job in (clouds, fireballs, iss):
        try:
            print("%s: %s" % (job.__name__, job()))
        except Exception as e:  # keep going; the old file stays in place
            failed += 1
            print("%s FAILED: %s" % (job.__name__, e), file=sys.stderr)
    sys.exit(1 if failed == 3 else 0)
