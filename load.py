"""LOAD: save the database, CSV files and HTML report."""
import json
import sqlite3
from pathlib import Path

import pandas as pd

from .reference import NODI, SHOW, STATUS_HELP

TEMPLATE = Path(__file__).with_name("report_template.html")


def load(df, gaps, meta, out_dir, html_limit=5000):
    out_dir.mkdir(parents=True, exist_ok=True)
    not_missing = df["status"].isin(["MEASURED", "NON_NUMERIC_RESULT"])
    missing = df[~not_missing].sort_values(["npdes_id", "perm_feature_nmbr",
                                            "parameter_code", "monitoring_period_end_date"])
    reference = pd.DataFrame([(k, *v) for k, v in NODI.items()],
                             columns=["nodi_code", "description", "epa_status", "tool_group"])
    with sqlite3.connect(out_dir / "echo_gaps.sqlite") as db:
        df.to_sql("values_all", db, if_exists="replace", index=False)
        missing.to_sql("values_missing", db, if_exists="replace", index=False)
        gaps.to_sql("period_gaps", db, if_exists="replace", index=False)
        reference.to_sql("nodi_reference", db, if_exists="replace", index=False)
        pd.DataFrame([{"key": k, "value": json.dumps(v)} for k, v in meta.items()]).to_sql(
            "run_log", db, if_exists="replace", index=False)
    db.close()
    safe_csv(missing[SHOW], out_dir / "missing_values.csv")
    safe_csv(gaps, out_dir / "period_gaps.csv")
    (out_dir / "run_log.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    write_html(df, missing, gaps, meta, out_dir / "explorer.html", html_limit)


def safe_csv(frame, path):
    """Stop spreadsheet programs from running text cells as formulas."""
    frame = frame.copy()
    for col in frame.columns:
        frame[col] = frame[col].map(
            lambda v: "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v)
    frame.to_csv(path, index=False)


def write_html(df, missing, gaps, meta, path, limit):
    data = {
        "meta": meta,
        "counts": df["status"].value_counts().to_dict(),
        "help": STATUS_HELP,
        "missing": missing[SHOW].head(limit).to_dict("records"),
        "missingTotal": len(missing),
        "gaps": gaps.head(limit).to_dict("records"),
        "gapTotal": len(gaps),
    }
    payload = json.dumps(data, default=str).replace("<", "\\u003c")
    path.write_text(TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", payload), encoding="utf-8")
