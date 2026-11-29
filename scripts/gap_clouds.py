"""(Used by cloud_loop.py; the hourly "Gap clouds" job it came from has been retired.)
Fetch NOAA's hourly global satellite mosaic (GMGSI, longwave infrared) and save it
as a small picture the page can read.

Why: NASA GIBS (which the page reads directly, every 10 minutes) has no layer over
Europe, Africa, the Middle East or India. NOAA's GMGSI blends GOES-East, GOES-West,
Himawari and EUMETSAT's Meteosat-10 (0°) and Meteosat-9 (45.5°E), so it covers the gap.
It comes as a 7 MB NetCDF file, too heavy for the browser, hence this script.

Output, in the folder given as the first argument (default: ./sat-out):
  - gap-clouds.png   1440 x 720, whole globe at 0.25° a pixel (equirectangular, top = 90°N,
                     left = 180°W). Grey = GMGSI's 0-255 infrared value, averaged over each
                     cell (bigger = colder). Alpha 0 where there's no data (beyond about 73°N/S).
  - gap-clouds.json  {"time": scan time of the mosaic, "file": source file name, "made": ...}
The page turns the value into a temperature with its GAP_T table.

Source: NOAA/NESDIS GMGSI on the NOAA Open Data Dissemination program (AWS bucket
noaa-gmgsi-pds). NOAA asks for attribution and that altered data isn't presented as
original NOAA data; the page labels this as adapted.
Needs: numpy, netCDF4, Pillow.
"""
import json
import os
import re
import sys
import tempfile
import urllib.request
from datetime import datetime, timedelta, timezone

import numpy as np
import netCDF4
from PIL import Image

BUCKET = "https://noaa-gmgsi-pds.s3.amazonaws.com"
UA = {"User-Agent": "eyes-up-live gap clouds (github.com/savarsa530/eyes-up-live)"}
W, H = 1440, 720


def get(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def latest_key():
    """Newest GLOBCOMPLIR file, looking back up to 6 hours."""
    now = datetime.now(timezone.utc)
    for h in range(0, 7):
        t = now - timedelta(hours=h)
        prefix = t.strftime("GMGSI_LW/%Y/%m/%d/%H/")
        xml = get(f"{BUCKET}/?list-type=2&prefix={prefix}").decode("utf-8")
        keys = sorted(k for k in re.findall(r"<Key>([^<]+\.nc)</Key>", xml) if "GLOBCOMPLIR" in k)
        if keys:
            return keys[-1]
    raise RuntimeError("no GMGSI file in the last 6 hours")


def regrid(path):
    d = netCDF4.Dataset(path)
    v = np.ma.filled(d["data"][0].astype("float32"), np.nan)
    v[(v < 0) | (v > 255)] = np.nan
    lat = np.asarray(d["lat"][:, 0], dtype="float64")   # rows: north to south, uneven spacing
    lon = np.asarray(d["lon"][0, :], dtype="float64")   # columns: about 0.072° apart
    t = int(d["time"][0])
    d.close()
    # Average every source pixel into its 0.25° cell.
    row = np.floor((90 - lat) * H / 180).astype(int).clip(0, H - 1)
    col = np.floor(((lon + 180) % 360) * W / 360).astype(int).clip(0, W - 1)
    ok = np.isfinite(v)
    cell = (row[:, None] * W + col[None, :])[ok]
    s = np.bincount(cell, weights=v[ok], minlength=W * H)
    n = np.bincount(cell, minlength=W * H)
    mean = np.where(n > 0, s / np.maximum(n, 1), 0).reshape(H, W)
    have = (n > 0).reshape(H, W)
    # Safety net: a cell that got no source pixel between two that did takes their average.
    for y in range(1, H - 1):
        hole = ~have[y] & have[y - 1] & have[y + 1]
        if hole.any():
            mean[y, hole] = (mean[y - 1, hole] + mean[y + 1, hole]) / 2
            have[y, hole] = True
    return mean, have, t


def main(out):
    key = latest_key()
    os.makedirs(out, exist_ok=True)
    with tempfile.NamedTemporaryFile(suffix=".nc") as f:
        f.write(get(f"{BUCKET}/{key}", timeout=300))
        f.flush()
        mean, have, t = regrid(f.name)
    if have.mean() < .6:
        raise RuntimeError("mosaic covers only %.0f%% of the globe" % (have.mean() * 100))
    la = np.dstack([np.round(mean).clip(0, 255).astype("uint8"), np.where(have, 255, 0).astype("uint8")])
    Image.fromarray(la, "LA").save(os.path.join(out, "gap-clouds.png"), optimize=True)
    meta = {"time": datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "file": key, "made": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "NOAA/NESDIS GMGSI longwave infrared (GOES-East, GOES-West, Meteosat-10, Meteosat-9, Himawari-9), "
                      "averaged to 0.25 degrees by Eyes Up"}
    with open(os.path.join(out, "gap-clouds.json"), "w") as f:
        json.dump(meta, f)
    return "%s (%s), covers %.0f%%" % (meta["time"], key.rsplit("/", 1)[-1], have.mean() * 100)


if __name__ == "__main__":
    print(main(sys.argv[1] if len(sys.argv) > 1 else "sat-out"))
