"""Explain every missing DMR entry. Never estimates a measurement."""
import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from . import pipeline
from .reference import NODI

KEYS = ["npdes_id", "perm_feature_nmbr", "parameter_code", "monitoring_period_end_date"]
NARROW = ["monitoring_location_code", "statistical_base_code", "value_type_code"]
ENTRY = ["value", "unit", "reason_code", "reason_note", "evidence_reference", "entered_by"]

# What to say when ECHO gives no NODI code. None of these guesses a cause.
DEFAULT_REASON = {
    "MISSING_OVERDUE_IN_ECHO": "ECHO records the DMR value as overdue. The cause is not stated.",
    "MISSING_UNEXPLAINED": "Reason not documented in this data.",
    "NOT_YET_DUE": "The report was not yet due on the as-of date.",
    "OPTIONAL_NOT_REPORTED": "Monitoring is marked optional.",
    "NON_NUMERIC_RESULT": "Reported as too numerous to count.",
    "NO_SCHEDULED_PERIOD": "No scheduled monitoring period.",
    "MISSING_UNKNOWN_CODE": "A NODI code is present but this tool does not recognise it.",
    "UNREADABLE_VALUE": "The value field cannot be read as one number.",
    "CONFLICT_VALUE_AND_NODI": "A value and a NODI code are both present.",
    "POSSIBLE_GAP_NO_ROW": "No row for this period. It may or may not have been required.",
}
NEEDS_RECORD = {"MISSING_UNEXPLAINED", "MISSING_OVERDUE_IN_ECHO", "MISSING_UNKNOWN_CODE",
                "POSSIBLE_GAP_NO_ROW"}


def read_records(path):
    rec = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    rec.columns = [c.strip().lower() for c in rec.columns]
    missing = [c for c in KEYS + ENTRY if c not in rec.columns]
    if missing:
        raise SystemExit("Records file is missing columns: " + ", ".join(missing))
    for col in NARROW:
        if col not in rec.columns:
            rec[col] = ""
    for col in KEYS + NARROW + ENTRY:
        rec[col] = rec[col].str.strip()
    # Ignore template lines that nobody filled in.
    rec = rec[rec[["value", "reason_code", "reason_note"]].ne("").any(axis=1)].copy()
    for col, width in (("perm_feature_nmbr", 3), ("parameter_code", 5)):
        digits = rec[col].str.fullmatch(r"\d+")
        rec.loc[digits, col] = rec.loc[digits, col].str.zfill(width)
    for col in ("npdes_id", "reason_code"):
        rec[col] = rec[col].str.upper()
    parsed = pd.to_datetime(rec["monitoring_period_end_date"], format="mixed", errors="coerce")
    if parsed.isna().any():
        raise SystemExit("Records file has a blank or unreadable monitoring_period_end_date.")
    rec["monitoring_period_end_date"] = parsed.dt.strftime("%Y-%m-%d")
    return rec.drop_duplicates().reset_index(drop=True)


def match(records, targets):
    """Map target row -> record. A record must fit exactly one target, and vice versa."""
    hits, problems = {}, []
    for n, rec in records.iterrows():
        mask = pd.Series(True, index=targets.index)
        for col in KEYS:
            mask &= targets[col] == rec[col]
        for col in NARROW:
            if rec[col]:
                mask &= targets[col] == rec[col]
        found = list(targets.index[mask])
        if not rec["evidence_reference"] or not rec["entered_by"]:
            problem = "No evidence_reference or entered_by"
        elif rec["value"] and pd.isna(pd.to_numeric(rec["value"], errors="coerce")):
            problem = "value is not a number"
        elif rec["value"] and not rec["unit"]:
            problem = "value has no unit"
        elif rec["reason_code"] and rec["reason_code"] not in NODI:
            problem = "reason_code is not a known NODI code"
        elif not found:
            problem = "Matches no missing entry"
        elif len(found) > 1:
            problem = "Matches several entries; add location, statistical base or value type"
        else:
            hits.setdefault(found[0], []).append(n)
            continue
        problems.append(dict(rec, problem=problem))
    for target, rows in list(hits.items()):
        if len(rows) > 1:
            problems += [dict(records.loc[n], problem="Two records for one entry") for n in rows]
            del hits[target]
    return {t: records.loc[r[0]] for t, r in hits.items()}, pd.DataFrame(problems)


def fill(values, gaps, records):
    gap_rows = gaps.rename(columns={"expected_period_end": "monitoring_period_end_date"})
    table = pd.concat([values, gap_rows], ignore_index=True)
    for col in KEYS + NARROW + ["status", "nodi_code", "reason", "dmr_value_nmbr",
                                "violation_code", "parameter_desc"]:
        table[col] = table[col].fillna("").astype(str)

    targets = table[table["status"] != "MEASURED"]
    hits, problems = match(records, targets)

    out = []
    for i, row in table.iterrows():
        status = row["status"]
        item = {c: row[c] for c in KEYS + NARROW + ["parameter_desc", "status",
                                                    "dmr_value_nmbr", "nodi_code", "violation_code"]}
        item.update(why_missing="", reason_source="", value_from_your_record="", unit="",
                    proposed_nodi_code="", evidence_reference="", entered_by="", review_note="")
        if status != "MEASURED":
            if row["nodi_code"] and row["reason"] and status == "MISSING_WITH_REASON":
                item.update(why_missing=row["reason"], reason_source="ECHO NODI code")
            else:
                item.update(why_missing=DEFAULT_REASON.get(status, row["reason"]),
                            reason_source="Tool: describes the data only")
        rec = hits.get(i)
        if rec is not None:
            code = rec["reason_code"]
            text = rec["reason_note"] or (NODI[code][0] if code else "")
            notes = []
            if code and row["nodi_code"] and code != row["nodi_code"]:
                notes.append(f"Your code {code} differs from ECHO code {row['nodi_code']}")
            if code and NODI[code][1] == "Inactive":
                notes.append(f"Code {code} is inactive for new DMR submissions")
            if rec["value"]:
                notes.append("A value exists in your records but not in ECHO: verify and "
                             "consider a DMR correction")
            if text and status != "MISSING_WITH_REASON":
                item.update(why_missing=text, reason_source="Your record")
            elif text:
                notes.append("Your note: " + text)
            item.update(value_from_your_record=rec["value"], unit=rec["unit"],
                        proposed_nodi_code=code, evidence_reference=rec["evidence_reference"],
                        entered_by=rec["entered_by"], review_note=". ".join(notes))
        out.append(item)
    return pd.DataFrame(out), problems


def save(filled, problems, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)

    def write(frame, name):
        frame = frame.copy()
        for col in ("parameter_desc", "why_missing", "unit", "evidence_reference",
                    "entered_by", "review_note", "reason_note"):
            if col in frame:
                frame[col] = frame[col].map(
                    lambda v: "'" + v if str(v)[:1] in ("=", "+", "-", "@") else v)
        frame.to_csv(out_dir / name, index=False)

    write(filled, "dmr_filled.csv")
    todo = filled[filled["status"].isin(NEEDS_RECORD) & (filled["reason_source"] != "Your record")]
    blank = todo[KEYS + NARROW + ["parameter_desc", "status"]].assign(**{c: "" for c in ENTRY})
    # Never overwrite a template that someone may have typed into.
    name, n = "records_to_complete.csv", 1
    while (out_dir / name).exists():
        n += 1
        name = f"records_to_complete_{n}.csv"
    write(blank, name)
    if problems.empty:
        (out_dir / "records_rejected.csv").unlink(missing_ok=True)
    else:
        write(problems, "records_rejected.csv")
    return len(blank), name


def main(argv=None):
    p = argparse.ArgumentParser(description="WhyBlank: fill in why DMR entries are missing.")
    p.add_argument("--file", type=Path, nargs="+", required=True, help="ECHO DMR CSV or zip")
    p.add_argument("--records", type=Path, help="your completed lab/operator records CSV")
    p.add_argument("--only", nargs="+", help="keep only these permit IDs")
    p.add_argument("--as-of", default=date.today().isoformat())
    p.add_argument("--out", type=Path, default=Path("filled"))
    a = p.parse_args(argv)
    permits = {x.upper() for x in a.only} if a.only else None
    records = read_records(a.records) if a.records else pd.DataFrame(columns=KEYS + NARROW + ENTRY)
    values, gaps, _ = pipeline.run(a.file, a.out / "etl", date.fromisoformat(a.as_of).isoformat(), permits)
    filled, problems = fill(values, gaps, records)
    left, name = save(filled, problems, a.out)
    print(f"Saved {a.out / 'dmr_filled.csv'}\n"
          f"Entries still needing a record: {left} (see {a.out / name})\n"
          f"Records rejected: {len(problems)}")

