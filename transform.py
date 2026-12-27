"""TRANSFORM: clean the data, classify every value and find period gaps."""
import pandas as pd

from .reference import NODI, OPTIONAL, REQUIRED, SERIES

def clean(df):
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise SystemExit("Input is not an ECHO DMR file. Missing columns: " + ", ".join(missing))
    df = df.copy()
    for col in OPTIONAL:
        if col not in df.columns:
            df[col] = ""
    for col in REQUIRED + OPTIONAL:
        df[col] = df[col].fillna("").astype(str).str.strip()
    for col in ["npdes_id", "nodi_code", "violation_code", "optional_monitoring_flag",
                "stay_type_code", "dmr_value_qualifier_code"]:
        df[col] = df[col].str.upper()
    # EPA notes that leading zeros can be lost in the CSV.
    for col, width in (("perm_feature_nmbr", 3), ("parameter_code", 5)):
        digits = df[col].str.fullmatch(r"\d+")
        df.loc[digits, col] = df.loc[digits, col].str.zfill(width)
    for col in ["monitoring_period_end_date", "dmr_due_date", "value_received_date"]:
        parsed = pd.to_datetime(df[col].where(df[col] != ""), format="mixed", errors="coerce")
        bad = (df[col] != "") & parsed.isna()
        if bad.any():
            raise SystemExit(f"{int(bad.sum())} unreadable dates in {col}, e.g. {df.loc[bad, col].iloc[0]!r}")
        df[col] = parsed.dt.strftime("%Y-%m-%d").fillna("")
    return df


def one_row_per_value(df):
    """ECHO can repeat a value once per violation. Merge repeats and keep all codes."""
    fallback = df[SERIES + ["limit_id", "limit_set_id", "limit_season_id",
                            "monitoring_period_end_date"]].agg("|".join, axis=1)
    form_id = df["npdes_id"] + "|" + df["dmr_form_value_id"]
    df = df.assign(value_key=form_id.where(df["dmr_form_value_id"] != "", fallback))

    def join(values):
        return ";".join(sorted({v for v in values if v}))

    repeated = df["value_key"].duplicated(keep=False)
    if not repeated.any():
        return df.reset_index(drop=True)
    dup = df[repeated]
    agg = {c: "first" for c in df.columns if c != "value_key"}
    agg.update({"violation_code": join, "nodi_code": join, "dmr_value_nmbr": join})
    merged = dup.groupby("value_key", sort=False, as_index=False).agg(agg)
    return pd.concat([df[~repeated], merged], ignore_index=True)


def classify_row(row, as_of):
    """Return (status, rule). The order of these rules matters and is deliberate."""
    value, code = row["dmr_value_nmbr"], row["nodi_code"]
    violations = set(row["violation_code"].split(";"))
    number = pd.to_numeric(value, errors="coerce")
    if value and pd.isna(number):
        return "UNREADABLE_VALUE", f"R0: value field '{value}' is not one number"
    if value and code:
        return "CONFLICT_VALUE_AND_NODI", "R1: value and NODI code both present"
    if value:
        return "MEASURED", "R2: numeric value present"
    if code:
        if code in NODI:
            return "MISSING_WITH_REASON", f"R3: NODI code {code}"
        return "MISSING_UNKNOWN_CODE", f"R4: unrecognised NODI code {code}"
    if row["dmr_value_qualifier_code"] == "T":
        return "NON_NUMERIC_RESULT", "R5: qualifier T without a number"
    if violations & {"D80", "D90"}:
        return "MISSING_OVERDUE_IN_ECHO", "R6: ECHO violation code D80/D90"
    if not row["monitoring_period_end_date"]:
        return "NO_SCHEDULED_PERIOD", "R7: blank monitoring period end date"
    if row["optional_monitoring_flag"] == "Y":
        return "OPTIONAL_NOT_REPORTED", "R8: optional monitoring flag"
    if row["dmr_due_date"] and row["dmr_due_date"] > as_of:
        return "NOT_YET_DUE", f"R9: due {row['dmr_due_date']}, after as-of {as_of}"
    if row["monitoring_period_end_date"] > as_of:
        return "NOT_YET_DUE", f"R10: period ends after as-of {as_of}"
    return "MISSING_UNEXPLAINED", "R11: blank value with no documented reason"


def classify(df, as_of):
    df = df.copy()
    results = [classify_row(r, as_of) for r in df.to_dict("records")]
    df["status"] = [s for s, _ in results]
    df["rule"] = [r for _, r in results]
    info = df["nodi_code"].map(NODI)
    df["reason"] = [i[0] if isinstance(i, tuple) else d for i, d in zip(info, df["nodi_desc"])]
    df["reason_group"] = [i[2] if isinstance(i, tuple) else "" for i in info]
    df["nodi_code_status"] = [i[1] if isinstance(i, tuple) else "" for i in info]
    # NaN, never 0, when there is no reported number.
    df["value_numeric"] = pd.to_numeric(df["dmr_value_nmbr"], errors="coerce")
    return df


def find_period_gaps(df, as_of):
    """Reporting periods with NO row at all, between the first and last row of a series.

    These are leads to check, not findings. Seasonal and irregular series are skipped.
    """
    gaps, skipped = [], 0
    dated = df[df["monitoring_period_end_date"] != ""]
    for key, group in dated.groupby(SERIES, sort=True):
        ends = pd.to_datetime(group["monitoring_period_end_date"]).drop_duplicates().sort_values()
        months = sorted({d.year * 12 + d.month - 1 for d in ends})
        seasonal = not set(group["limit_season_id"]) <= {"", "0"}
        month_end = all(d.is_month_end for d in ends)
        declared = {int(x) for x in pd.to_numeric(group["nmbr_of_report"], errors="coerce").dropna() if x > 0}
        steps = pd.Series(months).diff().dropna().astype(int)
        if len(declared) == 1:
            step = declared.pop()
        elif not declared and len(months) >= 4 and (steps == steps.mode().iloc[0]).mean() >= 0.6:
            step = int(steps.mode().iloc[0])
        else:
            step = 0
        if seasonal or not month_end or step < 1:
            skipped += 1
            continue
        present = set(months)
        for left, right in zip(months, months[1:]):
            for m in range(left + step, right, step):
                end = (pd.Timestamp(year=m // 12, month=m % 12 + 1, day=1) + pd.offsets.MonthEnd(0))
                if m not in present and end.strftime("%Y-%m-%d") <= as_of:
                    gaps.append(dict(zip(SERIES, key),
                                     parameter_desc=group["parameter_desc"].iloc[0],
                                     expected_period_end=end.strftime("%Y-%m-%d"),
                                     cadence_months=step,
                                     status="POSSIBLE_GAP_NO_ROW"))
    columns = SERIES + ["parameter_desc", "expected_period_end", "cadence_months", "status"]
    return pd.DataFrame(gaps, columns=columns), skipped
