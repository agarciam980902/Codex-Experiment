# TER080 CAE Calculator (MVP)

## What this tool does
This repository provides an end-to-end calculator for **FICHA TER080** (Rehabilitación profunda de un edificio terciario existente) under the Spain CAE scheme.

It computes annual final energy savings with:

**AETOTAL = Fp · (EFi − EFf)**

Where:
- `EFi`: annual final energy consumption before intervention (kWh/year)
- `EFf`: annual final energy consumption after intervention (kWh/year)
- `Fp`: weighting factor

## Architecture (brief)
The MVP follows a clean, minimal layered architecture:

- **UI layer**: `streamlit_app.py`
  - Single-page web app with tabs:
    - Certificate input
    - Billing input
    - Saved cases
    - Export/Report
- **Domain layer**: `app/domain/ter080.py`
  - Formula + annualization logic (pure functions).
- **Data/validation layer**: `app/data/schemas.py`
  - Dataclass schemas with explicit validation rules for billing records and case-level rules.
- **Persistence layer**: `app/persistence/sqlite_store.py`
  - SQLite storage for saved cases.
- **Reporting/export layer**: `app/reporting/report_builder.py`
  - Markdown calculation report + JSON/CSV export helpers.
- **Tests**: `tests/`
  - Unit tests for formula, annualization, and validation.

## Input pathways
### 1) Certificate-driven (default)
Users provide:
- `EFi` (kWh/year)
- `EFf` (kWh/year)
- `Fp`

### 2) Billing-driven
Users provide billing records for before and after intervention:
- carrier
- period start/end
- consumption in kWh

The app:
1. Aggregates consumption per stage.
2. Sums covered days.
3. Annualizes with linear scaling by days covered:
   - `annual_kwh = measured_kwh * (365 / covered_days)`

## Assumptions & warnings
- Units are kWh and kWh/year only.
- Negative values are rejected.
- If `EFf > EFi`:
  - The case can still be saved,
  - but a prominent warning is shown,
  - and a text justification is required.
- Billing annualization warns when period coverage is below 300 days.
- Billing pathway assumes no overlap correction between records (simple MVP aggregation).

## Run locally
### Option A: local Python
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

### Option B: Docker
```bash
docker compose up --build
```
Then open http://localhost:8501

## Run tests
```bash
pytest -q
```
