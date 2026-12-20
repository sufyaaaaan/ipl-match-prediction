# dataset/

| File | What it is |
|---|---|
| `ipl_sample_5000.csv` | Committed random sample (seed 42) of the research dataset, identical 40-column schema (~1.8 MB) |
| `catalog_sample.csv` | 240 ball-by-ball scenarios shown in the web catalog (also seeded into the PHP database) |
| `DATA_DICTIONARY.md` | Every column explained |
| `scripts/make_sample.py` | Regenerates the 5,000-row sample from the full file |
| `scripts/make_catalog_sample.py` | Regenerates the catalog sample (and `backend-php/resources/catalog.csv`) |
| `scripts/validate_dataset.py` | Schema / range / formula checks for either file |

**Full dataset:** 290,752 rows x 40 columns, 104 MB - above GitHub's 100 MB limit, so it is not committed
(documented sample subset, as the assignment allows). Place the file at `data/ipl_dynamic_match_prediction.csv`
to retrain with `python ml/train.py`. Feature engineering lives in `backend/features.py`; the evaluation
protocol (match-grouped 80/20 split) is described in `docs/technical_report.md`.
