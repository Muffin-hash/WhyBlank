"""EXTRACT: download from ECHO or read a file you already have."""
import hashlib
import io
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone

import pandas as pd

from .reference import API_URL, VERSION

def download(permit, start, end, raw_dir, pause=2.0, tries=4):
    """Download one permit from ECHO. One request at a time, with back-off."""
    params = {"p_id": permit}
    if start:
        params["start_date"] = start
    if end:
        params["end_date"] = end
    url = API_URL + "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"User-Agent": f"echo-gap-explorer/{VERSION}"})
    for attempt in range(1, tries + 1):
        time.sleep(pause)
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                body = response.read()
            break
        except urllib.error.HTTPError as err:
            if err.code not in (429, 500, 502, 503, 504) or attempt == tries:
                raise SystemExit(f"ECHO returned HTTP {err.code} for {permit}. Try again later.")
        except urllib.error.URLError as err:
            if attempt == tries:
                raise SystemExit(f"Could not reach ECHO: {err.reason}")
        time.sleep(30 * attempt)
    header = body[:5000].decode("utf-8-sig", "replace").split("\n")[0].lower()
    if "npdes_id" not in header:
        raise SystemExit(f"ECHO did not return a data CSV for {permit}. It began: {body[:200]!r}")
    raw_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = raw_dir / f"{permit}_{stamp}.csv"
    path.write_bytes(body)  # keep the untouched original
    return path, url


def read_source(path, permits=None):
    """Read CSV (or a zip holding one CSV) as text, in chunks so large files fit."""
    def chunks(handle):
        reader = pd.read_csv(handle, dtype=str, keep_default_na=False,
                             chunksize=200_000, encoding="utf-8-sig")
        for chunk in reader:
            chunk.columns = [c.strip().lower() for c in chunk.columns]
            chunk = chunk.rename(columns={"external_permit_nmbr": "npdes_id"})
            if permits and "npdes_id" in chunk:
                chunk = chunk[chunk["npdes_id"].str.strip().str.upper().isin(permits)]
            yield chunk

    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
            if len(names) != 1:
                raise SystemExit(f"{path.name}: expected exactly one CSV inside the zip.")
            with archive.open(names[0]) as raw:
                parts = list(chunks(io.TextIOWrapper(raw, encoding="utf-8-sig")))
    else:
        parts = list(chunks(path))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()
