# Rules and limits

## Statuses
| Status | Meaning |
|---|---|
| MEASURED | A number was reported (a reported 0 counts as a number). |
| NON_NUMERIC_RESULT | No number, but a 'too numerous to count' qualifier was reported. |
| MISSING_WITH_REASON | No number; the record carries a NODI code explaining why. |
| MISSING_UNKNOWN_CODE | No number; the NODI code is not in this tool's reference table. |
| MISSING_OVERDUE_IN_ECHO | No number or NODI code; ECHO records a D80/D90 non-receipt code. |
| NOT_YET_DUE | No number yet, and the DMR due date is after the as-of date. |
| OPTIONAL_NOT_REPORTED | No number; the record says monitoring is optional. |
| MISSING_UNEXPLAINED | No number, NODI code or D80/D90. The data shows no reason. Review it. |
| NO_SCHEDULED_PERIOD | No number and no monitoring period (unscheduled limit set). |
| UNREADABLE_VALUE | The value field is not a single number. Check the source. |
| CONFLICT_VALUE_AND_NODI | Both a number and a NODI code are present. Check the source. |
| POSSIBLE_GAP_NO_ROW | A period with no row at all, inferred from spacing. A lead to check. |

The order of the rules (R0-R11) is in `classify_row` in `dmr/transform.py`.

## How it follows ECHO's definitions
- Column names and NODI codes follow EPA's published data dictionaries (links below).
- A blank value is never turned into 0. NODI B (below detection) is not turned into 0 either.
- D80/D90 codes are copied from ECHO. The tool does not decide that anything is a violation.
- A NODI code is a reported reason. It does not prove the reason was acceptable.
- The `reason_group` column is this tool's own grouping, not an EPA category.
- Downloads are one at a time, with a pause and back-off. For large jobs use bulk files.

This is a design based on EPA's public documentation. It is not an EPA certification
or approval, and it is not legal advice. Check ECHO's current terms and notices before use.

## Limits
- Not yet tested on live ECHO data. Test data is made up.
- ECHO says some missing measurements create no violation, mainly for some non-major permits.
- "Possible gaps" are inferred from the spacing of periods. They are leads, not findings.
  Gaps before the first or after the last row cannot be seen. Seasonal series are skipped.
- A permit with no rows at all cannot be judged.
- Bulk files have no DMR due date, so recent blanks may show as unexplained instead of not yet due.
- ECHO data can lag the state or EPA source system. Report data errors through ECHO.

## Sources
- https://echo.epa.gov/help/reports/effluent-charts-help
- https://echo.epa.gov/tools/data-downloads/icis-npdes-dmr-summary
- https://echo.epa.gov/tools/web-services/effluent-charts

