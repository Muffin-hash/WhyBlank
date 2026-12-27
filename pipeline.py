"""Runs Extract, Transform and Load in order, plus the command line."""
import argparse
from datetime import date, datetime, timezone
from pathlib import Path

import pandas as pd

from .extract import download, read_source, sha256
from .load import load
from .reference import VERSION
from .transform import classify, clean, find_period_gaps, one_row_per_value

def run(paths, out_dir, as_of, permits=None, urls=None):
    frames, sources = [], []
    for i, path in enumerate(paths):
        frame = read_source(path, permits)
        sources.append({"file": path.name, "sha256": sha256(path), "rows_read": len(frame),
                        "url": urls[i] if urls else None})
        frames.append(frame)
    raw = pd.concat(frames, ignore_index=True).fillna("")
    if raw.empty:
        raise SystemExit("No rows found. Check the permit ID and date range. "
                         "No rows does not mean that nothing is missing.")
    cleaned = clean(raw).drop_duplicates()
    values = classify(one_row_per_value(cleaned), as_of)
    gaps, skipped = find_period_gaps(values, as_of)
    meta = {"tool_version": VERSION, "run_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "as_of": as_of, "sources": sources, "input_rows": len(raw),
            "values_after_merging_repeats": len(values),
            "status_counts": values["status"].value_counts().to_dict(),
            "possible_period_gaps": len(gaps), "series_skipped_for_gap_check": skipped}
    load(values, gaps, meta, out_dir)
    return values, gaps, meta


def main(argv=None):
    p = argparse.ArgumentParser(description="WhyBlank: find and explain missing NPDES DMR measurements.")
    src = p.add_mutually_exclusive_group(required=True)
    src.add_argument("--file", type=Path, nargs="+", help="ECHO CSV or zip file(s) you downloaded")
    src.add_argument("--permit", nargs="+", help="NPDES permit ID(s) to download from ECHO")
    p.add_argument("--only", nargs="+", help="with --file: keep only these permit IDs")
    p.add_argument("--start", help="with --permit: start date MM/DD/YYYY")
    p.add_argument("--end", help="with --permit: end date MM/DD/YYYY")
    p.add_argument("--as-of", default=date.today().isoformat(), help="YYYY-MM-DD (default: today)")
    p.add_argument("--out", type=Path, default=Path("output"))
    a = p.parse_args(argv)
    as_of = date.fromisoformat(a.as_of).isoformat()
    urls, permits = None, None
    if a.permit:
        results = [download(x.upper(), a.start, a.end, a.out / "raw") for x in a.permit]
        paths, urls = [r[0] for r in results], [r[1] for r in results]
    else:
        paths = a.file
        permits = {x.upper() for x in a.only} if a.only else None
    _, gaps, meta = run(paths, a.out, as_of, permits, urls)
    for status, n in meta["status_counts"].items():
        print(f"{status:26s}{n:>8d}")
    print(f"Possible period gaps: {len(gaps)}\nOpen {a.out / 'explorer.html'} in a web browser.")
