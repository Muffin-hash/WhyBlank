"""Tests for date parsing, rule order and record matching (MADE-UP data).

Run: python -m unittest discover tests
"""
import unittest

import pandas as pd

from dmr import filler
from dmr.reference import REQUIRED
from dmr.transform import classify_row, clean


def raw(**changes):
    base = dict.fromkeys(REQUIRED, "")
    base.update(npdes_id="xx0000000", perm_feature_nmbr="1", parameter_code="530")
    base.update(changes)
    return pd.DataFrame([base])


def value_row(**changes):
    base = dict.fromkeys(["dmr_value_nmbr", "nodi_code", "violation_code",
                          "dmr_value_qualifier_code", "optional_monitoring_flag",
                          "dmr_due_date"], "")
    base["monitoring_period_end_date"] = "2026-06-30"
    base.update(changes)
    return base


class DateTest(unittest.TestCase):
    def test_common_date_formats(self):
        for text in ("06/30/2026", "2026-06-30", "30-JUN-26"):
            cleaned = clean(raw(monitoring_period_end_date=text))
            self.assertEqual(cleaned.monitoring_period_end_date.iloc[0], "2026-06-30", text)

    def test_unreadable_date_stops_the_run(self):
        with self.assertRaises(SystemExit):
            clean(raw(monitoring_period_end_date="not a date"))


class RuleTest(unittest.TestCase):
    def check(self, status, **changes):
        self.assertEqual(classify_row(value_row(**changes), "2026-12-27")[0], status)

    def test_rules(self):
        self.check("MEASURED", dmr_value_nmbr="0")
        self.check("UNREADABLE_VALUE", dmr_value_nmbr="abc")
        self.check("MISSING_WITH_REASON", nodi_code="C", violation_code="D90")
        self.check("NO_SCHEDULED_PERIOD", monitoring_period_end_date="")
        self.check("OPTIONAL_NOT_REPORTED", optional_monitoring_flag="Y")
        self.check("MISSING_UNEXPLAINED")


class MatchTest(unittest.TestCase):
    def test_record_fitting_two_entries_is_rejected(self):
        keys = dict(zip(filler.KEYS, ["XX0000000", "001", "00530", "2026-06-30"]))
        narrow = dict.fromkeys(filler.NARROW, "")
        targets = pd.DataFrame([{**keys, **narrow, "value_type_code": code}
                                for code in ("C1", "C2")])
        entry = dict.fromkeys(filler.ENTRY, "")
        entry.update(reason_code="C", evidence_reference="LOG-1", entered_by="A. Tester")
        hits, problems = filler.match(pd.DataFrame([{**keys, **narrow, **entry}]), targets)
        self.assertEqual(hits, {})
        self.assertIn("several", problems.problem.iloc[0])


if __name__ == "__main__":
    unittest.main()
