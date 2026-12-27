"""Tests with MADE-UP data. Run: python -m unittest discover tests"""
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from dmr import filler
from dmr import pipeline as etl

SAMPLE = Path(__file__).parent.parent / "data" / "sample_made_up_data.csv"


def record(end, value="", unit="", code="", note="", evidence="LAB-1", who="A. Tester"):
    return ["XX0000000", "1", "530", end, value, unit, code, note, evidence, who]


class FillerTest(unittest.TestCase):
    def run_with(self, rows):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "records.csv"
            pd.DataFrame(rows, columns=filler.KEYS + filler.ENTRY).to_csv(path, index=False)
            values, gaps, _ = etl.run([SAMPLE], Path(tmp) / "etl", "2026-12-27")
            filled, problems = filler.fill(values, gaps, filler.read_records(path))
        return filled.set_index("monitoring_period_end_date"), problems

    def test_without_records_no_value_is_invented(self):
        filled, _ = self.run_with([])
        self.assertTrue((filled.value_from_your_record == "").all())
        self.assertEqual(filled.loc["2026-07-31", "why_missing"], "Reason not documented in this data.")
        self.assertEqual(filled.loc["2026-03-31", "why_missing"], "No Discharge")
        self.assertTrue((filled[filled.status != "MEASURED"].why_missing != "").all())

    def test_documented_record_fills_new_columns_only(self):
        filled, problems = self.run_with([record("07/31/2026", "8.1", "mg/L", note="Sent late")])
        row = filled.loc["2026-07-31"]
        self.assertEqual((row.value_from_your_record, row.why_missing, row.dmr_value_nmbr),
                         ("8.1", "Sent late", ""))
        self.assertTrue(problems.empty)

    def test_gap_row_can_be_explained(self):
        filled, _ = self.run_with([record("06/30/2026", code="F")])
        self.assertEqual(filled.loc["2026-06-30", "why_missing"], "Insufficient Flow for Sampling")

    def test_bad_records_are_rejected(self):
        filled, problems = self.run_with([
            record("07/31/2026", "8.1", "mg/L", evidence=""),
            record("05/31/2026", "abc", "mg/L"),
            record("01/31/2026", "99", "mg/L"),   # already measured
        ])
        self.assertEqual(len(problems), 3)
        self.assertTrue((filled.value_from_your_record == "").all())


if __name__ == "__main__":
    unittest.main()
