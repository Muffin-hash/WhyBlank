"""Tests with MADE-UP data (permit XX0000000 does not exist).

Run:  python -m unittest discover tests
"""
import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from dmr import pipeline as tool

COLUMNS = ["npdes_id", "perm_feature_nmbr", "parameter_code", "parameter_desc",
           "monitoring_location_code", "statistical_base_code", "value_type_code",
           "limit_season_id", "dmr_form_value_id", "monitoring_period_end_date",
           "dmr_value_nmbr", "dmr_value_qualifier_code", "nodi_code", "violation_code",
           "dmr_due_date"]


def row(i, end, value="", code="", violation="", due="", qualifier="", param="530"):
    return dict(zip(COLUMNS, ["XX0000000", "1", param, "MADE-UP solids", "1", "MK", "C2", "0",
                              str(i), end, value, qualifier, code, violation, due]))


ROWS = [
    row(1, "01/31/2026", "12.5"),
    row(2, "02/28/2026", "0"),                                   # a real zero
    row(3, "03/31/2026", code="C"),
    row(4, "04/30/2026", code="B"),
    row(5, "05/31/2026", violation="D90"),
    # June 2026 deliberately has no row
    row(6, "07/31/2026"),                                        # blank, no reason
    row(7, "08/31/2026", code="??"),
    row(8, "09/30/2026", "3", code="C"),
    row(9, "10/31/2026", qualifier="T"),
    row(10, "11/30/2026", due="01/15/2027"),
    row(10, "11/30/2026", due="01/15/2027"),                     # exact duplicate
]


class ToolTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        source = Path(cls.tmp.name) / "made_up.csv"
        with open(source, "w", newline="") as handle:
            writer = csv.DictWriter(handle, COLUMNS)
            writer.writeheader()
            writer.writerows(ROWS)
        cls.out = Path(cls.tmp.name) / "out"
        cls.values, cls.gaps, cls.meta = tool.run([source], cls.out, "2026-12-27")
        cls.by_id = cls.values.set_index("dmr_form_value_id")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_statuses(self):
        expected = ["MEASURED", "MEASURED", "MISSING_WITH_REASON", "MISSING_WITH_REASON",
                    "MISSING_OVERDUE_IN_ECHO", "MISSING_UNEXPLAINED", "MISSING_UNKNOWN_CODE",
                    "CONFLICT_VALUE_AND_NODI", "NON_NUMERIC_RESULT", "NOT_YET_DUE"]
        self.assertEqual([self.by_id.loc[str(i), "status"] for i in range(1, 11)], expected)

    def test_missing_is_never_zero(self):
        self.assertEqual(self.by_id.loc["2", "value_numeric"], 0)
        for i in "34567":
            self.assertTrue(self.by_id.loc[i, "value_numeric"] != self.by_id.loc[i, "value_numeric"])

    def test_no_invented_violations(self):
        self.assertEqual(list(self.by_id[self.by_id.violation_code != ""].index), ["5"])

    def test_gap_and_zero_padding(self):
        self.assertEqual(list(self.gaps.expected_period_end), ["2026-06-30"])
        self.assertEqual(self.gaps.parameter_code.iloc[0], "00530")

    def test_outputs(self):
        for name in ["echo_gaps.sqlite", "explorer.html", "missing_values.csv",
                     "period_gaps.csv", "run_log.json"]:
            self.assertTrue((self.out / name).stat().st_size > 0, name)
        db = sqlite3.connect(self.out / "echo_gaps.sqlite")
        self.assertEqual(db.execute("select count(*) from values_all").fetchone()[0], 10)
        self.assertEqual(db.execute("select count(*) from values_missing").fetchone()[0], 7)
        db.close()

    def test_wrong_file_is_rejected(self):
        bad = Path(self.tmp.name) / "bad.csv"
        bad.write_text("a,b\n1,2\n")
        with self.assertRaises(SystemExit):
            tool.run([bad], self.out / "bad", "2026-12-27")


if __name__ == "__main__":
    unittest.main()
