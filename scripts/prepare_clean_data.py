import csv
import os
from datetime import datetime
from collections import Counter

SRC_RAW = os.path.expandvars(r"%USERPROFILE%\Downloads\Airline_Flight_Delay_100000.csv")
OUT_DIR = r"C:\Users\Admin\.gemini\antigravity\scratch\airline-delay-powerbi-dashboard"
DATA_DIR = os.path.join(OUT_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

DAY_NAMES = {
    "1": ("Monday", "Mon"),
    "2": ("Tuesday", "Tue"),
    "3": ("Wednesday", "Wed"),
    "4": ("Thursday", "Thu"),
    "5": ("Friday", "Fri"),
    "6": ("Saturday", "Sat"),
    "7": ("Sunday", "Sun"),
}

MONTH_NAMES = {
    1: ("January", "Jan"),
    2: ("February", "Feb"),
    3: ("March", "Mar"),
    4: ("April", "Apr"),
    5: ("May", "May"),
    6: ("June", "Jun"),
    7: ("July", "Jul"),
    8: ("August", "Aug"),
    9: ("September", "Sep"),
    10: ("October", "Oct"),
    11: ("November", "Nov"),
    12: ("December", "Dec"),
}

CANCEL_REASONS = {
    "A": "Airline / Carrier",
    "B": "Weather",
    "C": "National Air System",
    "D": "Security",
}

DELAY_CAUSE_COLS = [
    ("AIRLINE_DELAY", "Airline"),
    ("WEATHER_DELAY", "Weather"),
    ("AIR_SYSTEM_DELAY", "Air System"),
    ("SECURITY_DELAY", "Security"),
    ("LATE_AIRCRAFT_DELAY", "Late Aircraft"),
]

def get_period(hour: int):
    if 0 <= hour <= 5:
        return "Night (00-05)", 1
    if 6 <= hour <= 11:
        return "Morning (06-11)", 2
    if 12 <= hour <= 16:
        return "Afternoon (12-16)", 3
    if 17 <= hour <= 20:
        return "Evening (17-20)", 4
    return "Late Night (21-23)", 5

def main():
    with open(SRC_RAW, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        raw_rows = list(reader)

    airlines = {}
    airports = {}
    dates_seen = set()

    fact_flights_fields = [
        "FLIGHT_ID",
        "FL_DATE",
        "YEAR",
        "MONTH",
        "DAY",
        "DAY_OF_WEEK",
        "DAY_NAME",
        "AIRLINE",
        "AIRLINE_NAME",
        "FLIGHT_NUMBER",
        "ORIGIN_AIRPORT",
        "ORIGIN_CITY",
        "DESTINATION_AIRPORT",
        "DESTINATION_CITY",
        "ROUTE",
        "ROUTE_CITY",
        "SCHEDULED_DEPARTURE_MIN",
        "SCHEDULED_DEPARTURE_HOUR",
        "SCHEDULED_DEPARTURE_PERIOD",
        "DEPARTURE_PERIOD_ORDER",
        "DEPARTURE_TIME_MIN",
        "DEPARTURE_DELAY",
        "TAXI_OUT",
        "SCHEDULED_TIME",
        "ELAPSED_TIME",
        "AIR_TIME",
        "DISTANCE",
        "TAXI_IN",
        "SCHEDULED_ARRIVAL_MIN",
        "ARRIVAL_TIME_MIN",
        "ARRIVAL_DELAY",
        "DIVERTED",
        "CANCELLED",
        "CANCELLATION_REASON",
        "CANCELLATION_REASON_DESC",
        "AIRLINE_DELAY",
        "WEATHER_DELAY",
        "AIR_SYSTEM_DELAY",
        "SECURITY_DELAY",
        "LATE_AIRCRAFT_DELAY",
        "TOTAL_ATTRIBUTED_DELAY",
        "FLIGHT_STATUS",
        "FLIGHT_DELAYED",
        "DELAY_SEVERITY",
        "DELAY_SEVERITY_ORDER",
        "DATA_QUALITY_NOTE",
    ]

    delay_reason_fields = [
        "DELAY_REASON_ID",
        "FLIGHT_ID",
        "FL_DATE",
        "AIRLINE",
        "ORIGIN_AIRPORT",
        "DESTINATION_AIRPORT",
        "DELAY_REASON_CODE",
        "DELAY_REASON",
        "DELAY_MINUTES",
    ]

    stats = Counter()
    fact_flights = []
    fact_delays = []
    delay_id = 1

    for idx, r in enumerate(raw_rows, start=1):
        fl_date = r["FL_DATE"].strip()
        dates_seen.add(fl_date)

        airline_code = r["AIRLINE"].strip()
        airline_name = r["AIRLINE_NAME"].strip()
        airlines[airline_code] = airline_name

        orig_ap = r["ORIGIN_AIRPORT"].strip()
        orig_city = r["ORIGIN_CITY"].strip()
        dest_ap = r["DESTINATION_AIRPORT"].strip()
        dest_city = r["DESTINATION_CITY"].strip()
        airports[orig_ap] = orig_city
        airports[dest_ap] = dest_city

        cancelled = int(r["CANCELLED"])
        diverted = int(r["DIVERTED"])

        sched_dep_min = int(float(r["SCHEDULED_DEPARTURE_MIN"]))
        sched_dep_hr = sched_dep_min // 60
        dep_period, dep_period_order = get_period(sched_dep_hr)

        day_name, _ = DAY_NAMES[r["DAY_OF_WEEK"].strip()]
        cancel_code = r["CANCELLATION_REASON"].strip()
        cancel_desc = CANCEL_REASONS.get(cancel_code, "") if cancelled == 1 else ""

        notes = []

        # Clean elapsed & air time
        elapsed_raw = r["ELAPSED_TIME"].strip()
        taxi_out_raw = r["TAXI_OUT"].strip()
        taxi_in_raw = r["TAXI_IN"].strip()
        elapsed_clean = ""
        air_time_clean = ""
        if elapsed_raw != "":
            el_val = int(round(float(elapsed_raw)))
            if el_val <= 0:
                stats["fixed_negative_elapsed"] += 1
                notes.append(f"Invalid ELAPSED_TIME ({el_val}) nulled")
                elapsed_clean = ""
                air_time_clean = ""
            else:
                elapsed_clean = str(el_val)
                if taxi_out_raw != "" and taxi_in_raw != "":
                    air_val = el_val - int(round(float(taxi_out_raw))) - int(round(float(taxi_in_raw)))
                    if air_val <= 0:
                        stats["fixed_nonpositive_airtime"] += 1
                        notes.append(f"ELAPSED_TIME ({el_val}) <= taxi sum; AIR_TIME nulled")
                        air_time_clean = ""
                    else:
                        air_time_clean = str(air_val)

        # Clean status, target, and delay causes
        arr_delay_raw = r["ARRIVAL_DELAY"].strip()
        cause_vals = {}
        if cancelled == 1:
            flight_status = "Cancelled"
            flight_delayed = ""
            delay_severity = "Cancelled"
            severity_order = 5
            for col, _ in DELAY_CAUSE_COLS:
                cause_vals[col] = ""
            total_attr_delay = ""
            stats["cancelled_rows"] += 1
        elif diverted == 1:
            # Original dataset mislabeled diverted rows as On Time / Delayed even with blank ARRIVAL_DELAY
            flight_status = "Diverted"
            flight_delayed = ""
            delay_severity = "Diverted"
            severity_order = 6
            for col, _ in DELAY_CAUSE_COLS:
                cause_vals[col] = ""
            total_attr_delay = ""
            stats["fixed_diverted_status"] += 1
            notes.append("Diverted flight with blank arrival delay reclassified from raw status to Diverted")
        else:
            arr_delay = int(round(float(arr_delay_raw)))
            if arr_delay >= 15:
                flight_status = "Delayed"
                flight_delayed = "Yes"
                if arr_delay < 30:
                    delay_severity = "Minor (15-29m)"
                    severity_order = 2
                elif arr_delay < 60:
                    delay_severity = "Moderate (30-59m)"
                    severity_order = 3
                else:
                    delay_severity = "Severe (60+m)"
                    severity_order = 4
                stats["delayed_rows"] += 1
            else:
                flight_status = "On Time"
                flight_delayed = "No"
                delay_severity = "On Time (<15m)"
                severity_order = 1
                stats["ontime_rows"] += 1

            attr_sum = 0
            for col, label in DELAY_CAUSE_COLS:
                v = int(round(float(r[col] or 0)))
                cause_vals[col] = str(v)
                attr_sum += v
                if v > 0:
                    fact_delays.append({
                        "DELAY_REASON_ID": delay_id,
                        "FLIGHT_ID": idx,
                        "FL_DATE": fl_date,
                        "AIRLINE": airline_code,
                        "ORIGIN_AIRPORT": orig_ap,
                        "DESTINATION_AIRPORT": dest_ap,
                        "DELAY_REASON_CODE": col,
                        "DELAY_REASON": label,
                        "DELAY_MINUTES": v,
                    })
                    delay_id += 1
            total_attr_delay = str(attr_sum)

        def fmt_int_str(val):
            s = val.strip()
            return "" if s == "" else str(int(round(float(s))))

        fact_flights.append({
            "FLIGHT_ID": idx,
            "FL_DATE": fl_date,
            "YEAR": r["YEAR"].strip(),
            "MONTH": r["MONTH"].strip(),
            "DAY": r["DAY"].strip(),
            "DAY_OF_WEEK": r["DAY_OF_WEEK"].strip(),
            "DAY_NAME": day_name,
            "AIRLINE": airline_code,
            "AIRLINE_NAME": airline_name,
            "FLIGHT_NUMBER": r["FLIGHT_NUMBER"].strip(),
            "ORIGIN_AIRPORT": orig_ap,
            "ORIGIN_CITY": orig_city,
            "DESTINATION_AIRPORT": dest_ap,
            "DESTINATION_CITY": dest_city,
            "ROUTE": f"{orig_ap} -> {dest_ap}",
            "ROUTE_CITY": f"{orig_city} -> {dest_city}",
            "SCHEDULED_DEPARTURE_MIN": sched_dep_min,
            "SCHEDULED_DEPARTURE_HOUR": sched_dep_hr,
            "SCHEDULED_DEPARTURE_PERIOD": dep_period,
            "DEPARTURE_PERIOD_ORDER": dep_period_order,
            "DEPARTURE_TIME_MIN": fmt_int_str(r["DEPARTURE_TIME_MIN"]),
            "DEPARTURE_DELAY": fmt_int_str(r["DEPARTURE_DELAY"]),
            "TAXI_OUT": fmt_int_str(taxi_out_raw),
            "SCHEDULED_TIME": fmt_int_str(r["SCHEDULED_TIME"]),
            "ELAPSED_TIME": elapsed_clean,
            "AIR_TIME": air_time_clean,
            "DISTANCE": fmt_int_str(r["DISTANCE"]),
            "TAXI_IN": fmt_int_str(taxi_in_raw),
            "SCHEDULED_ARRIVAL_MIN": fmt_int_str(r["SCHEDULED_ARRIVAL_MIN"]),
            "ARRIVAL_TIME_MIN": fmt_int_str(r["ARRIVAL_TIME_MIN"]),
            "ARRIVAL_DELAY": fmt_int_str(arr_delay_raw),
            "DIVERTED": diverted,
            "CANCELLED": cancelled,
            "CANCELLATION_REASON": cancel_code,
            "CANCELLATION_REASON_DESC": cancel_desc,
            "AIRLINE_DELAY": cause_vals["AIRLINE_DELAY"],
            "WEATHER_DELAY": cause_vals["WEATHER_DELAY"],
            "AIR_SYSTEM_DELAY": cause_vals["AIR_SYSTEM_DELAY"],
            "SECURITY_DELAY": cause_vals["SECURITY_DELAY"],
            "LATE_AIRCRAFT_DELAY": cause_vals["LATE_AIRCRAFT_DELAY"],
            "TOTAL_ATTRIBUTED_DELAY": total_attr_delay,
            "FLIGHT_STATUS": flight_status,
            "FLIGHT_DELAYED": flight_delayed,
            "DELAY_SEVERITY": delay_severity,
            "DELAY_SEVERITY_ORDER": severity_order,
            "DATA_QUALITY_NOTE": "; ".join(notes),
        })

    def write_csv(filename, fieldnames, rows):
        p = os.path.join(DATA_DIR, filename)
        with open(p, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(rows)
        print(f"Wrote {filename}: {len(rows)} rows")

    write_csv("Fact_Flights.csv", fact_flights_fields, fact_flights)
    write_csv("Fact_Delay_Reasons.csv", delay_reason_fields, fact_delays)

    dim_airline_rows = [{"AIRLINE": k, "AIRLINE_NAME": v} for k, v in sorted(airlines.items())]
    write_csv("Dim_Airline.csv", ["AIRLINE", "AIRLINE_NAME"], dim_airline_rows)

    dim_airport_rows = [{"AIRPORT_CODE": k, "CITY": v, "AIRPORT_LABEL": f"{k} ({v})"} for k, v in sorted(airports.items())]
    write_csv("Dim_Airport.csv", ["AIRPORT_CODE", "CITY", "AIRPORT_LABEL"], dim_airport_rows)

    dim_date_rows = []
    for ds in sorted(dates_seen):
        dt = datetime.strptime(ds, "%Y-%m-%d")
        m_name, m_short = MONTH_NAMES[dt.month]
        dow = dt.isoweekday()
        d_name, d_short = DAY_NAMES[str(dow)]
        q = (dt.month - 1) // 3 + 1
        dim_date_rows.append({
            "DATE": ds,
            "YEAR": dt.year,
            "QUARTER": f"Q{q}",
            "QUARTER_NUM": q,
            "MONTH_NUM": dt.month,
            "MONTH_NAME": m_name,
            "MONTH_SHORT": m_short,
            "DAY_OF_MONTH": dt.day,
            "DAY_OF_WEEK": dow,
            "DAY_NAME": d_name,
            "DAY_SHORT": d_short,
            "IS_WEEKEND": "Weekend" if dow >= 6 else "Weekday",
            "WEEK_OF_YEAR": int(dt.strftime("%W")) + 1,
        })
    write_csv(
        "Dim_Date.csv",
        ["DATE", "YEAR", "QUARTER", "QUARTER_NUM", "MONTH_NUM", "MONTH_NAME", "MONTH_SHORT", "DAY_OF_MONTH", "DAY_OF_WEEK", "DAY_NAME", "DAY_SHORT", "IS_WEEKEND", "WEEK_OF_YEAR"],
        dim_date_rows,
    )

    print("Cleaning stats:", dict(stats))


if __name__ == "__main__":
    main()
