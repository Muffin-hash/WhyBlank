# DMR Missing-Data Tools
Finds missing measurements in EPA ECHO discharge data and records why they are missing.
Independent tool, not an official EPA product. It never estimates a measurement.

## Files
| File | What it is |
|---|---|
| `run_explorer.py` | Start the ETL explorer |
| `run_filler.py` | Start the DMR filler |
| `dmr/extract.py` | Extract: download or read data |
| `dmr/transform.py` | Transform: clean, classify, find gaps |
| `dmr/load.py` | Load: database, CSV, HTML report |
| `dmr/pipeline.py` | Runs the three ETL steps |
| `dmr/filler.py` | Adds the reason for each missing entry |
| `dmr/reference.py` | NODI codes, statuses, column names |
| `dmr/report_template.html` | Layout of the HTML report |
| `tests/` | Automatic tests |
| `data/` | Made-up sample data |
| `docs/RULES.md` | Statuses, rules, limits and sources |

## Install (Python 3.9 or newer)
    pip install -r requirements.txt
    python -m unittest discover tests

## Use
    python run_explorer.py --file data/sample_made_up_data.csv
    python run_explorer.py --permit YOUR_PERMIT_ID
    python run_filler.py --file YOUR_DMR.csv
    python run_filler.py --file YOUR_DMR.csv --records filled/records_to_complete.csv

Explorer results go to `output/`, filler results to `filled/`.
In the records file, `evidence_reference` and `entered_by` are required, a `value`
needs a `unit`, and `reason_code` is an EPA NODI code.
