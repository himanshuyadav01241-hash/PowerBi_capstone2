# Airline Flight Delay Power BI Dashboard

Clean star-schema dataset and 3-page Power BI Desktop project built from the 100,000-row 2015 Airline Flight Delay dataset.

## Project Files
- `AirlineDelayDashboard.pbip` — Power BI Project file (open directly in **Power BI Desktop**)
- `AirlineDelayDashboard.SemanticModel/` — TMSL Star-Schema Semantic Model (`model.bim` with 5 tables, 5 relationships, 24 DAX measures)
- `AirlineDelayDashboard.Report/` — 3-page Power BI Report (`report.json`, 39 visuals, custom `AirlineAviationTheme.json`)
- `data/` — Cleaned Star-Schema CSV tables & `Data_Cleaning_Report.md`:
  - `Fact_Flights.csv` (100,000 rows, unique `FLIGHT_ID`, cleaned `Diverted` status and invalid air-time/elapsed-time fixes)
  - `Fact_Delay_Reasons.csv` (138,961 rows linked `*:1` via `FLIGHT_ID`)
  - `Dim_Date.csv` (365 rows, 2015 calendar)
  - `Dim_Airline.csv` (14 carriers)
  - `Dim_Airport.csv` (20 airports)
- `scripts/` — Reproducible Python pipeline:
  - `prepare_clean_data.py` — Cleans raw CSV and generates Star-Schema CSVs
  - `build_pbip.py` — Builds `AirlineDelayDashboard.pbip` + Semantic Model
  - `build_report.py` — Builds the 3-page `report.json`
  - `validate_project.py` — Validates JSON, relationships, measure/column references, and zero-overlap visual layout

## Dashboard Pages
1. **Executive Overview**: 5 KPI cards (`Total Flights`, `On-Time Rate`, `Delay Rate`, `Avg Arrival Delay`, `Cancelled Flights`), Monthly Flight Volume & Delay Rate combo chart, Flight Outcome donut chart, Delay Rate by Airline bar chart, Delay Severity distribution, and 4 slicers.
2. **Delay Drivers & Timing**: Root-cause delay minutes donut chart (`Airline`, `Air System`, `Late Aircraft`, `Weather`, `Security`), Delayed Flights & Delay Rate by Scheduled Departure Hour combo chart, Delay Rate by Day of Week, Delay Cause Mix by Carrier 100% stacked bar, and Cancellation Reasons.
3. **Airports & Routes**: Origin vs Destination Airport Delay Rate (with `USERELATIONSHIP`), Route Operational Performance table, Avg Taxi-Out Time by Origin Airport, and operational KPI cards.

## How to Open & Save as `.pbix`
1. Double-click `AirlineDelayDashboard.pbip` (or open it from **Power BI Desktop → File → Open report**).
2. Click **Refresh** on the Home ribbon if prompted to load local CSVs into memory.
3. Optional: **File → Save as → `.pbix`** if you want a single portable `.pbix` copy alongside the `.pbip` project.
