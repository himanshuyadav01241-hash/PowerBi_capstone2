# Airline Flight Delay — Data Cleaning & Star Schema Report

## 1. Source Data & Provenance
- **Raw Source**: `C:\Users\Admin\Downloads\Airline_Flight_Delay_100000.csv` (100,000 simulated 2015 US flight records across 14 historical carriers and 20 major airports; structured like US DOT BTS On-Time Performance data).
- **Existing Draft Reference**: `C:\Users\Admin\Downloads\Cleaned_Airline_Flight_Delay.csv` and `Delay_Reasons_For_Donut_Chart.csv`.

---

## 2. Data Quality Issues Identified & Fixed
| # | Issue Found in Raw / Draft CSV | Impact if Unfixed | Fix Applied in Clean Dataset | Affected Rows |
|---|-------------------------------|-------------------|------------------------------|---------------|
| 1 | **Diverted flights mislabeled** (`DIVERTED = 1` had `FLIGHT_STATUS` = `On Time` or `Delayed` and `FLIGHT_DELAYED` = `No`/`Yes`, even though `ARRIVAL_DELAY` is blank) | Inflates `On Time`/`Delayed` counts and causes `Flights` delay-cause sums to disagree with `Delay_Reasons_For_Donut_Chart.csv` | Reclassified `DIVERTED = 1` rows to `FLIGHT_STATUS = "Diverted"`, `DELAY_SEVERITY = "Diverted"`, `FLIGHT_DELAYED = ""` (blank), and cleared post-arrival delay cause columns | **234** |
| 2 | **Negative `ELAPSED_TIME`** (`-3.0` min on `2015-08-02` WN 4762 `ORD -> BWI`) | Distorts average flight duration | Nulled invalid negative `ELAPSED_TIME` and flagged in `DATA_QUALITY_NOTE` | **1** |
| 3 | **Non-positive implied Air Time** (`ELAPSED_TIME <= TAXI_OUT + TAXI_IN`) | Produces impossible negative/zero airborne duration | Derived `AIR_TIME = ELAPSED_TIME - TAXI_OUT - TAXI_IN`, nulled when `<= 0`, and flagged in `DATA_QUALITY_NOTE` | **13** |
| 4 | **No primary key to link delay causes** (`2,564` combinations of `(FL_DATE, AIRLINE, ORIGIN_AIRPORT, DESTINATION_AIRPORT)` occur 2–3 times) | Prevents a 1-to-many relationship between flights and unpivoted delay reasons (`Fact_Delay_Reasons`) | Added sequential `FLIGHT_ID` (`1..100000`) to `Fact_Flights` and foreign key `FLIGHT_ID` to `Fact_Delay_Reasons` (`1:*`) | **100,000** |
| 5 | **Duplicate date column** (`FL_DATE` and `FLIGHT_DATE` 100% identical in draft CSV) | Clutters Power BI field list | Kept single standardized `FL_DATE` (`YYYY-MM-DD`) linked to `Dim_Date[DATE]` | **100,000** |

---

## 3. Clean Star-Schema Output Files (`data/`)
1. **`Fact_Flights.csv`** (`100,000` rows, `46` columns):
   - Operational outcomes: **On Time** (`63,894`), **Delayed** (`34,036`), **Cancelled** (`1,836`), **Diverted** (`234`).
   - Added analytical attributes: `FLIGHT_ID`, `ROUTE` (`ORD -> ATL`), `ROUTE_CITY`, `SCHEDULED_DEPARTURE_HOUR`, `SCHEDULED_DEPARTURE_PERIOD` + `DEPARTURE_PERIOD_ORDER`, `AIR_TIME`, `CANCELLATION_REASON_DESC`, `TOTAL_ATTRIBUTED_DELAY`, `DELAY_SEVERITY` + `DELAY_SEVERITY_ORDER`, `DATA_QUALITY_NOTE`.
2. **`Fact_Delay_Reasons.csv`** (`138,961` rows, `9` columns):
   - Unpivoted non-zero delay causes (`Airline`, `Weather`, `Air System`, `Security`, `Late Aircraft`) for completed delayed flights, linked `*:1` via `FLIGHT_ID` to `Fact_Flights`.
3. **`Dim_Date.csv`** (`365` rows): Full 2015 calendar (`DATE`, `YEAR`, `QUARTER`, `MONTH_NUM`, `MONTH_NAME`, `MONTH_SHORT`, `DAY_OF_MONTH`, `DAY_OF_WEEK`, `DAY_NAME`, `DAY_SHORT`, `IS_WEEKEND`, `WEEK_OF_YEAR`).
4. **`Dim_Airline.csv`** (`14` rows): Carrier IATA code (`AIRLINE`) and full airline name (`AIRLINE_NAME`).
5. **`Dim_Airport.csv`** (`20` rows): Airport IATA code (`AIRPORT_CODE`), `CITY`, and `AIRPORT_LABEL` (`ATL (Atlanta)`).
