import json
import os
import uuid
import zipfile
import shutil

PROJECT_DIR = r"C:\Users\Admin\.gemini\antigravity\scratch\airline-delay-powerbi-dashboard"
DATA_DIR = os.path.join(PROJECT_DIR, "data")
SM_DIR = os.path.join(PROJECT_DIR, "AirlineDelayDashboard.SemanticModel")
RPT_DIR = os.path.join(PROJECT_DIR, "AirlineDelayDashboard.Report")

os.makedirs(os.path.join(SM_DIR, ".pbi"), exist_ok=True)
os.makedirs(os.path.join(RPT_DIR, "StaticResources", "SharedResources", "BaseThemes"), exist_ok=True)
os.makedirs(os.path.join(RPT_DIR, "StaticResources", "RegisteredResources"), exist_ok=True)

# Copy CY24SU10.json from local Power BI Desktop Capstone.pbix if available
cap_pbix = os.path.expandvars(r"%USERPROFILE%\Downloads\Capstone.pbix")
cy_dst = os.path.join(RPT_DIR, "StaticResources", "SharedResources", "BaseThemes", "CY24SU10.json")
with zipfile.ZipFile(cap_pbix) as z:
    with open(cy_dst, "wb") as f:
        f.write(z.read("Report/StaticResources/SharedResources/BaseThemes/CY24SU10.json"))

def m_csv_expr(csv_name, columns_types):
    path = os.path.join(DATA_DIR, csv_name).replace("\\", "\\\\")
    # Power Query M string literal escapes backslash normally as literal in M? No, in M string literals backslash is literal!
    # Wait: in JSON we escape backslash as \\, and in M strings backslash is NOT an escape char!
    m_path = os.path.join(DATA_DIR, csv_name)
    type_pairs = ", ".join(f'{{"{col}", {mtype}}}' for col, mtype in columns_types)
    return [
        "let",
        f'    Source = Csv.Document(File.Contents("{m_path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        '    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        f'    ChangedTypes = Table.TransformColumnTypes(PromotedHeaders, {{{type_pairs}}}, "en-US")',
        "in",
        "    ChangedTypes"
    ]

def col_def(name, data_type, source_col=None, sort_by=None, hidden=False, summarize="none", fmt=None, data_cat=None, is_key=False):
    c = {
        "name": name,
        "dataType": data_type,
        "sourceColumn": source_col or name,
        "summarizeBy": summarize,
    }
    if sort_by:
        c["sortByColumn"] = sort_by
    if hidden:
        c["isHidden"] = True
    if fmt:
        c["formatString"] = fmt
    if data_cat:
        c["dataCategory"] = data_cat
    if is_key:
        c["isKey"] = True
    return c

def measure_def(name, expr, fmt="#,0", folder=None, desc=None):
    m = {
        "name": name,
        "expression": expr,
        "formatString": fmt,
    }
    if folder:
        m["displayFolder"] = folder
    if desc:
        m["description"] = desc
    return m

# Build TMSL model.bim
dim_date_cols = [
    col_def("DATE", "dateTime", fmt="yyyy-mm-dd", is_key=True),
    col_def("YEAR", "int64", fmt="0"),
    col_def("QUARTER", "string"),
    col_def("QUARTER_NUM", "int64", hidden=True),
    col_def("MONTH_NUM", "int64", hidden=True),
    col_def("MONTH_NAME", "string", sort_by="MONTH_NUM"),
    col_def("MONTH_SHORT", "string", sort_by="MONTH_NUM"),
    col_def("DAY_OF_MONTH", "int64", fmt="0"),
    col_def("DAY_OF_WEEK", "int64", hidden=True),
    col_def("DAY_NAME", "string", sort_by="DAY_OF_WEEK"),
    col_def("DAY_SHORT", "string", sort_by="DAY_OF_WEEK"),
    col_def("IS_WEEKEND", "string"),
    col_def("WEEK_OF_YEAR", "int64", fmt="0"),
]

dim_date_m = [
    ("DATE", "type date"), ("YEAR", "Int64.Type"), ("QUARTER", "type text"),
    ("QUARTER_NUM", "Int64.Type"), ("MONTH_NUM", "Int64.Type"), ("MONTH_NAME", "type text"),
    ("MONTH_SHORT", "type text"), ("DAY_OF_MONTH", "Int64.Type"), ("DAY_OF_WEEK", "Int64.Type"),
    ("DAY_NAME", "type text"), ("DAY_SHORT", "type text"), ("IS_WEEKEND", "type text"),
    ("WEEK_OF_YEAR", "Int64.Type")
]

dim_airline_cols = [
    col_def("AIRLINE", "string", is_key=True),
    col_def("AIRLINE_NAME", "string"),
]
dim_airline_m = [("AIRLINE", "type text"), ("AIRLINE_NAME", "type text")]

dim_airport_cols = [
    col_def("AIRPORT_CODE", "string", is_key=True),
    col_def("CITY", "string", data_cat="City"),
    col_def("AIRPORT_LABEL", "string"),
]
dim_airport_m = [("AIRPORT_CODE", "type text"), ("CITY", "type text"), ("AIRPORT_LABEL", "type text")]

fact_flights_cols = [
    col_def("FLIGHT_ID", "int64", is_key=True),
    col_def("FL_DATE", "dateTime", fmt="yyyy-mm-dd"),
    col_def("YEAR", "int64"),
    col_def("MONTH", "int64"),
    col_def("DAY", "int64"),
    col_def("DAY_OF_WEEK", "int64"),
    col_def("DAY_NAME", "string", sort_by="DAY_OF_WEEK"),
    col_def("AIRLINE", "string"),
    col_def("AIRLINE_NAME", "string"),
    col_def("FLIGHT_NUMBER", "int64"),
    col_def("ORIGIN_AIRPORT", "string"),
    col_def("ORIGIN_CITY", "string", data_cat="City"),
    col_def("DESTINATION_AIRPORT", "string"),
    col_def("DESTINATION_CITY", "string", data_cat="City"),
    col_def("ROUTE", "string"),
    col_def("ROUTE_CITY", "string"),
    col_def("SCHEDULED_DEPARTURE_MIN", "int64"),
    col_def("SCHEDULED_DEPARTURE_HOUR", "int64"),
    col_def("SCHEDULED_DEPARTURE_PERIOD", "string", sort_by="DEPARTURE_PERIOD_ORDER"),
    col_def("DEPARTURE_PERIOD_ORDER", "int64", hidden=True),
    col_def("DEPARTURE_TIME_MIN", "int64"),
    col_def("DEPARTURE_DELAY", "int64", summarize="average"),
    col_def("TAXI_OUT", "int64", summarize="average"),
    col_def("SCHEDULED_TIME", "int64", summarize="average"),
    col_def("ELAPSED_TIME", "int64", summarize="average"),
    col_def("AIR_TIME", "int64", summarize="average"),
    col_def("DISTANCE", "int64", summarize="average"),
    col_def("TAXI_IN", "int64", summarize="average"),
    col_def("SCHEDULED_ARRIVAL_MIN", "int64"),
    col_def("ARRIVAL_TIME_MIN", "int64"),
    col_def("ARRIVAL_DELAY", "int64", summarize="average"),
    col_def("DIVERTED", "int64"),
    col_def("CANCELLED", "int64"),
    col_def("CANCELLATION_REASON", "string"),
    col_def("CANCELLATION_REASON_DESC", "string"),
    col_def("AIRLINE_DELAY", "int64", summarize="sum"),
    col_def("WEATHER_DELAY", "int64", summarize="sum"),
    col_def("AIR_SYSTEM_DELAY", "int64", summarize="sum"),
    col_def("SECURITY_DELAY", "int64", summarize="sum"),
    col_def("LATE_AIRCRAFT_DELAY", "int64", summarize="sum"),
    col_def("TOTAL_ATTRIBUTED_DELAY", "int64", summarize="sum"),
    col_def("FLIGHT_STATUS", "string"),
    col_def("FLIGHT_DELAYED", "string"),
    col_def("DELAY_SEVERITY", "string", sort_by="DELAY_SEVERITY_ORDER"),
    col_def("DELAY_SEVERITY_ORDER", "int64", hidden=True),
    col_def("DATA_QUALITY_NOTE", "string"),
]

fact_flights_m = [
    ("FLIGHT_ID", "Int64.Type"), ("FL_DATE", "type date"), ("YEAR", "Int64.Type"),
    ("MONTH", "Int64.Type"), ("DAY", "Int64.Type"), ("DAY_OF_WEEK", "Int64.Type"),
    ("DAY_NAME", "type text"), ("AIRLINE", "type text"), ("AIRLINE_NAME", "type text"),
    ("FLIGHT_NUMBER", "Int64.Type"), ("ORIGIN_AIRPORT", "type text"), ("ORIGIN_CITY", "type text"),
    ("DESTINATION_AIRPORT", "type text"), ("DESTINATION_CITY", "type text"),
    ("ROUTE", "type text"), ("ROUTE_CITY", "type text"),
    ("SCHEDULED_DEPARTURE_MIN", "Int64.Type"), ("SCHEDULED_DEPARTURE_HOUR", "Int64.Type"),
    ("SCHEDULED_DEPARTURE_PERIOD", "type text"), ("DEPARTURE_PERIOD_ORDER", "Int64.Type"),
    ("DEPARTURE_TIME_MIN", "Int64.Type"), ("DEPARTURE_DELAY", "Int64.Type"),
    ("TAXI_OUT", "Int64.Type"), ("SCHEDULED_TIME", "Int64.Type"),
    ("ELAPSED_TIME", "Int64.Type"), ("AIR_TIME", "Int64.Type"),
    ("DISTANCE", "Int64.Type"), ("TAXI_IN", "Int64.Type"),
    ("SCHEDULED_ARRIVAL_MIN", "Int64.Type"), ("ARRIVAL_TIME_MIN", "Int64.Type"),
    ("ARRIVAL_DELAY", "Int64.Type"), ("DIVERTED", "Int64.Type"), ("CANCELLED", "Int64.Type"),
    ("CANCELLATION_REASON", "type text"), ("CANCELLATION_REASON_DESC", "type text"),
    ("AIRLINE_DELAY", "Int64.Type"), ("WEATHER_DELAY", "Int64.Type"),
    ("AIR_SYSTEM_DELAY", "Int64.Type"), ("SECURITY_DELAY", "Int64.Type"),
    ("LATE_AIRCRAFT_DELAY", "Int64.Type"), ("TOTAL_ATTRIBUTED_DELAY", "Int64.Type"),
    ("FLIGHT_STATUS", "type text"), ("FLIGHT_DELAYED", "type text"),
    ("DELAY_SEVERITY", "type text"), ("DELAY_SEVERITY_ORDER", "Int64.Type"),
    ("DATA_QUALITY_NOTE", "type text"),
]

fact_flights_measures = [
    measure_def("Total Flights", "COUNTROWS(Fact_Flights)", "#,0", "1. Volume & Status"),
    measure_def("Completed Flights", "CALCULATE(COUNTROWS(Fact_Flights), Fact_Flights[CANCELLED] = 0, Fact_Flights[DIVERTED] = 0)", "#,0", "1. Volume & Status"),
    measure_def("On-Time Flights", 'CALCULATE(COUNTROWS(Fact_Flights), Fact_Flights[FLIGHT_STATUS] = "On Time")', "#,0", "1. Volume & Status"),
    measure_def("Delayed Flights", 'CALCULATE(COUNTROWS(Fact_Flights), Fact_Flights[FLIGHT_STATUS] = "Delayed")', "#,0", "1. Volume & Status"),
    measure_def("Cancelled Flights", "CALCULATE(COUNTROWS(Fact_Flights), Fact_Flights[CANCELLED] = 1)", "#,0", "1. Volume & Status"),
    measure_def("Diverted Flights", "CALCULATE(COUNTROWS(Fact_Flights), Fact_Flights[DIVERTED] = 1)", "#,0", "1. Volume & Status"),
    measure_def("Disrupted Flights", "[Delayed Flights] + [Cancelled Flights] + [Diverted Flights]", "#,0", "1. Volume & Status"),
    measure_def("Delay Rate", "DIVIDE([Delayed Flights], [Completed Flights])", "0.0%", "2. Rates"),
    measure_def("On-Time Rate", "DIVIDE([On-Time Flights], [Completed Flights])", "0.0%", "2. Rates"),
    measure_def("Cancellation Rate", "DIVIDE([Cancelled Flights], [Total Flights])", "0.00%", "2. Rates"),
    measure_def("Diversion Rate", "DIVIDE([Diverted Flights], [Total Flights])", "0.00%", "2. Rates"),
    measure_def("Avg Arrival Delay (min)", "AVERAGE(Fact_Flights[ARRIVAL_DELAY])", "0.0", "3. Delays & Operations"),
    measure_def("Avg Departure Delay (min)", "AVERAGE(Fact_Flights[DEPARTURE_DELAY])", "0.0", "3. Delays & Operations"),
    measure_def("Avg Delay When Delayed (min)", 'CALCULATE(AVERAGE(Fact_Flights[ARRIVAL_DELAY]), Fact_Flights[FLIGHT_STATUS] = "Delayed")', "0.0", "3. Delays & Operations"),
    measure_def("Total Delay Minutes", 'CALCULATE(SUM(Fact_Flights[ARRIVAL_DELAY]), Fact_Flights[FLIGHT_STATUS] = "Delayed")', "#,0", "3. Delays & Operations"),
    measure_def("Avg Taxi-Out (min)", "AVERAGE(Fact_Flights[TAXI_OUT])", "0.0", "3. Delays & Operations"),
    measure_def("Avg Taxi-In (min)", "AVERAGE(Fact_Flights[TAXI_IN])", "0.0", "3. Delays & Operations"),
    measure_def("Avg Distance (mi)", "AVERAGE(Fact_Flights[DISTANCE])", "#,0", "3. Delays & Operations"),
    measure_def("Dest Flights", "CALCULATE([Total Flights], USERELATIONSHIP(Fact_Flights[DESTINATION_AIRPORT], Dim_Airport[AIRPORT_CODE]))", "#,0", "4. Destination Metrics"),
    measure_def("Dest Delay Rate", "CALCULATE([Delay Rate], USERELATIONSHIP(Fact_Flights[DESTINATION_AIRPORT], Dim_Airport[AIRPORT_CODE]))", "0.0%", "4. Destination Metrics"),
    measure_def("Dest Avg Arrival Delay", "CALCULATE([Avg Arrival Delay (min)], USERELATIONSHIP(Fact_Flights[DESTINATION_AIRPORT], Dim_Airport[AIRPORT_CODE]))", "0.0", "4. Destination Metrics"),
]

fact_delay_cols = [
    col_def("DELAY_REASON_ID", "int64", is_key=True),
    col_def("FLIGHT_ID", "int64"),
    col_def("FL_DATE", "dateTime", fmt="yyyy-mm-dd"),
    col_def("AIRLINE", "string"),
    col_def("ORIGIN_AIRPORT", "string"),
    col_def("DESTINATION_AIRPORT", "string"),
    col_def("DELAY_REASON_CODE", "string"),
    col_def("DELAY_REASON", "string"),
    col_def("DELAY_MINUTES", "int64", summarize="sum"),
]
fact_delay_m = [
    ("DELAY_REASON_ID", "Int64.Type"), ("FLIGHT_ID", "Int64.Type"), ("FL_DATE", "type date"),
    ("AIRLINE", "type text"), ("ORIGIN_AIRPORT", "type text"), ("DESTINATION_AIRPORT", "type text"),
    ("DELAY_REASON_CODE", "type text"), ("DELAY_REASON", "type text"), ("DELAY_MINUTES", "Int64.Type"),
]
fact_delay_measures = [
    measure_def("Total Cause Minutes", "SUM(Fact_Delay_Reasons[DELAY_MINUTES])", "#,0", "Delay Reasons"),
    measure_def("Delay Cause Share", "DIVIDE([Total Cause Minutes], CALCULATE([Total Cause Minutes], ALL(Fact_Delay_Reasons[DELAY_REASON])))", "0.0%", "Delay Reasons"),
    measure_def("Avg Cause Minutes", "AVERAGE(Fact_Delay_Reasons[DELAY_MINUTES])", "0.0", "Delay Reasons"),
]

def make_table(name, cols, m_cols, csv_name, measures=None, data_category=None):
    t = {
        "name": name,
        "columns": cols,
        "partitions": [
            {
                "name": name,
                "mode": "import",
                "source": {
                    "type": "m",
                    "expression": m_csv_expr(csv_name, m_cols),
                },
            }
        ],
    }
    if measures:
        t["measures"] = measures
    if data_category:
        t["dataCategory"] = data_category
    return t

model_bim = {
    "name": "AirlineDelayDashboard",
    "compatibilityLevel": 1567,
    "model": {
        "culture": "en-US",
        "defaultPowerBIDataSourceVersion": "powerBI_V3",
        "sourceQueryCulture": "en-US",
        "dataAccessOptions": {
            "legacyRedirects": True,
            "returnErrorValuesAsNull": True,
        },
        "tables": [
            make_table("Dim_Date", dim_date_cols, dim_date_m, "Dim_Date.csv", data_category="Time"),
            make_table("Dim_Airline", dim_airline_cols, dim_airline_m, "Dim_Airline.csv"),
            make_table("Dim_Airport", dim_airport_cols, dim_airport_m, "Dim_Airport.csv"),
            make_table("Fact_Flights", fact_flights_cols, fact_flights_m, "Fact_Flights.csv", measures=fact_flights_measures),
            make_table("Fact_Delay_Reasons", fact_delay_cols, fact_delay_m, "Fact_Delay_Reasons.csv", measures=fact_delay_measures),
        ],
        "relationships": [
            {
                "name": str(uuid.uuid4()),
                "fromTable": "Fact_Flights",
                "fromColumn": "FL_DATE",
                "toTable": "Dim_Date",
                "toColumn": "DATE",
                "isActive": True,
            },
            {
                "name": str(uuid.uuid4()),
                "fromTable": "Fact_Flights",
                "fromColumn": "AIRLINE",
                "toTable": "Dim_Airline",
                "toColumn": "AIRLINE",
                "isActive": True,
            },
            {
                "name": str(uuid.uuid4()),
                "fromTable": "Fact_Flights",
                "fromColumn": "ORIGIN_AIRPORT",
                "toTable": "Dim_Airport",
                "toColumn": "AIRPORT_CODE",
                "isActive": True,
            },
            {
                "name": str(uuid.uuid4()),
                "fromTable": "Fact_Flights",
                "fromColumn": "DESTINATION_AIRPORT",
                "toTable": "Dim_Airport",
                "toColumn": "AIRPORT_CODE",
                "isActive": False,
            },
            {
                "name": str(uuid.uuid4()),
                "fromTable": "Fact_Delay_Reasons",
                "fromColumn": "FLIGHT_ID",
                "toTable": "Fact_Flights",
                "toColumn": "FLIGHT_ID",
                "isActive": True,
            },
        ],
        "annotations": [
            {"name": "PBI_QueryOrder", "value": '["Dim_Date","Dim_Airline","Dim_Airport","Fact_Flights","Fact_Delay_Reasons"]'},
            {"name": "__PBI_TimeIntelligenceEnabled", "value": "0"},
        ],
    },
}

# Write PBIP files
with open(os.path.join(PROJECT_DIR, "AirlineDelayDashboard.pbip"), "w", encoding="utf-8") as f:
    json.dump({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": "AirlineDelayDashboard.Report"}}],
        "settings": {"enableAutoRecovery": True},
    }, f, indent=2)

with open(os.path.join(SM_DIR, "definition.pbism"), "w", encoding="utf-8") as f:
    json.dump({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "1.0",
        "settings": {},
    }, f, indent=2)

with open(os.path.join(SM_DIR, ".platform"), "w", encoding="utf-8") as f:
    json.dump({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": "AirlineDelayDashboard"},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid4())},
    }, f, indent=2)

with open(os.path.join(SM_DIR, ".pbi", "editorSettings.json"), "w", encoding="utf-8") as f:
    json.dump({
        "version": "1.0",
        "showHiddenFields": False,
        "autodetectRelationships": False,
        "parallelQueryLoading": True,
        "typeDetectionEnabled": True,
        "relationshipImportEnabled": False,
        "relationshipRefreshEnabled": False,
        "runBackgroundAnalysis": True,
        "shouldNotifyUserOfNameConflictResolution": True,
    }, f, indent=2)

with open(os.path.join(SM_DIR, "model.bim"), "w", encoding="utf-8") as f:
    json.dump(model_bim, f, indent=2)

with open(os.path.join(SM_DIR, "diagramLayout.json"), "w", encoding="utf-8") as f:
    json.dump({
        "version": "1.1.0",
        "diagrams": [{
            "ordinal": 0,
            "scrollPosition": {"x": 0, "y": 0},
            "nodes": [
                {"location": {"x": 380, "y": 160}, "nodeIndex": "Fact_Flights", "size": {"height": 340, "width": 240}, "zIndex": 0},
                {"location": {"x": 720, "y": 160}, "nodeIndex": "Fact_Delay_Reasons", "size": {"height": 260, "width": 240}, "zIndex": 1},
                {"location": {"x": 40, "y": 20}, "nodeIndex": "Dim_Date", "size": {"height": 260, "width": 220}, "zIndex": 2},
                {"location": {"x": 40, "y": 310}, "nodeIndex": "Dim_Airline", "size": {"height": 160, "width": 220}, "zIndex": 3},
                {"location": {"x": 380, "y": 540}, "nodeIndex": "Dim_Airport", "size": {"height": 180, "width": 220}, "zIndex": 4},
            ],
            "name": "All tables",
            "zoomValue": 100,
            "pinKeyFieldsToTop": False,
            "showExtraHeaderInfo": False,
            "hideKeyFieldsWhenCollapsed": False,
            "tablesLocked": False,
        }],
        "selectedDiagram": "All tables",
        "defaultDiagram": "All tables",
    }, f, indent=2)

# Report metadata files
with open(os.path.join(RPT_DIR, "definition.pbir"), "w", encoding="utf-8") as f:
    json.dump({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/1.0.0/schema.json",
        "version": "4.0",
        "datasetReference": {"byPath": {"path": "../AirlineDelayDashboard.SemanticModel"}},
    }, f, indent=2)

with open(os.path.join(RPT_DIR, ".platform"), "w", encoding="utf-8") as f:
    json.dump({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": "AirlineDelayDashboard"},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid4())},
    }, f, indent=2)

print("Semantic model & PBIP scaffolding created successfully!")
