import hashlib
import json
import os

PROJECT_DIR = r"C:\Users\Admin\.gemini\antigravity\scratch\airline-delay-powerbi-dashboard"
RPT_DIR = os.path.join(PROJECT_DIR, "AirlineDelayDashboard.Report")


def vid(seed: str) -> str:
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:20]


def lit(val: str) -> dict:
    return {"expr": {"Literal": {"Value": val}}}


def solid(hex_color: str) -> dict:
    return {"solid": {"color": lit(f"'{hex_color}'")}}


def col_expr(alias: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Source": alias}}, "Property": prop}}


def meas_expr(alias: str, prop: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Source": alias}}, "Property": prop}}


def make_vc(name_seed, x, y, w, h, z, single_visual, filters=None):
    vname = vid(name_seed)
    cfg = {
        "name": vname,
        "layouts": [{
            "id": 0,
            "position": {
                "x": x, "y": y, "z": z,
                "width": w, "height": h,
                "tabOrder": z,
            },
        }],
        "singleVisual": single_visual,
    }
    return {
        "x": x, "y": y, "z": z,
        "width": w, "height": h,
        "config": json.dumps(cfg, separators=(",", ":")),
        "filters": json.dumps(filters or [], separators=(",", ":")),
        "tabOrder": z,
    }


def base_vc_objects(title_text, bg_color="#FFFFFF"):
    return {
        "title": [{
            "properties": {
                "show": lit("true"),
                "text": lit(f"'{title_text}'"),
                "titleWrap": lit("true"),
                "fontSize": lit("11D"),
                "fontColor": solid("#0F2744"),
            }
        }],
        "background": [{
            "properties": {
                "show": lit("true"),
                "color": solid(bg_color),
                "transparency": lit("0D"),
            }
        }],
        "border": [{
            "properties": {
                "show": lit("true"),
                "color": solid("#E1E6EE"),
                "width": lit("1D"),
                "radius": lit("10D"),
            }
        }],
    }


def make_banner(seed, x, y, w, h, z, title, subtitle):
    sv = {
        "visualType": "textbox",
        "drillFilterOtherVisuals": True,
        "objects": {
            "general": [{
                "properties": {
                    "paragraphs": [
                        {
                            "textRuns": [{
                                "value": title,
                                "textStyle": {
                                    "fontWeight": "bold",
                                    "fontSize": "14pt",
                                    "color": "#FFFFFF",
                                    "fontFamily": "Segoe UI",
                                },
                            }]
                        },
                        {
                            "textRuns": [{
                                "value": subtitle,
                                "textStyle": {
                                    "fontSize": "9pt",
                                    "color": "#CBD5E1",
                                    "fontFamily": "Segoe UI",
                                },
                            }]
                        },
                    ]
                }
            }]
        },
        "vcObjects": {
            "background": [{
                "properties": {
                    "show": lit("true"),
                    "color": solid("#0F2744"),
                    "transparency": lit("0D"),
                }
            }],
            "border": [{
                "properties": {
                    "show": lit("true"),
                    "color": solid("#0F2744"),
                    "width": lit("0D"),
                    "radius": lit("10D"),
                }
            }],
        },
    }
    return make_vc(seed, x, y, w, h, z, sv)


def make_slicer(seed, x, y, w, h, z, entity, col, label):
    alias = entity[0].lower()
    sv = {
        "visualType": "slicer",
        "projections": {
            "Values": [{"queryRef": f"{entity}.{col}", "active": True}]
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [{"Name": alias, "Entity": entity, "Type": 0}],
            "Select": [{
                **col_expr(alias, col),
                "Name": f"{entity}.{col}",
                "NativeReferenceName": col,
            }],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "data": [{"properties": {"mode": lit("'Dropdown'")}}],
            "header": [{
                "properties": {
                    "show": lit("true"),
                    "text": lit(f"'{label}'"),
                    "fontSize": lit("9D"),
                    "fontColor": solid("#0F2744"),
                }
            }],
        },
        "vcObjects": {
            "background": [{"properties": {"show": lit("true"), "color": solid("#FFFFFF"), "transparency": lit("0D")}}],
            "border": [{"properties": {"show": lit("true"), "color": solid("#E1E6EE"), "width": lit("1D"), "radius": lit("8D")}}],
        },
    }
    return make_vc(seed, x, y, w, h, z, sv)


def make_card(seed, x, y, w, h, z, entity, measure, title, accent="#0F2744"):
    alias = "m"
    sv = {
        "visualType": "card",
        "projections": {
            "Values": [{"queryRef": f"{entity}.{measure}"}]
        },
        "prototypeQuery": {
            "Version": 2,
            "From": [{"Name": alias, "Entity": entity, "Type": 0}],
            "Select": [{
                **meas_expr(alias, measure),
                "Name": f"{entity}.{measure}",
                "NativeReferenceName": measure,
            }],
        },
        "drillFilterOtherVisuals": True,
        "objects": {
            "labels": [{
                "properties": {
                    "color": solid(accent),
                    "fontSize": lit("26D"),
                }
            }],
            "categoryLabels": [{
                "properties": {
                    "show": lit("false"),
                }
            }],
        },
        "vcObjects": base_vc_objects(title),
    }
    return make_vc(seed, x, y, w, h, z, sv)


def make_chart(
    seed, visual_type, x, y, w, h, z, title,
    cat_entity, cat_col,
    y_items,
    series_entity=None, series_col=None,
    y2_items=None,
    sort_by_cat_asc=False,
    sort_by_first_y_desc=True,
    show_labels=True,
    filters=None,
):
    from_map = {}
    def get_alias(ent):
        if ent not in from_map:
            from_map[ent] = f"t{len(from_map)}"
        return from_map[ent]

    c_alias = get_alias(cat_entity)
    selects = [{
        **col_expr(c_alias, cat_col),
        "Name": f"{cat_entity}.{cat_col}",
        "NativeReferenceName": cat_col,
    }]
    projections = {
        "Category": [{"queryRef": f"{cat_entity}.{cat_col}", "active": True}]
    }

    if series_entity and series_col:
        s_alias = get_alias(series_entity)
        selects.append({
            **col_expr(s_alias, series_col),
            "Name": f"{series_entity}.{series_col}",
            "NativeReferenceName": series_col,
        })
        projections["Series"] = [{"queryRef": f"{series_entity}.{series_col}", "active": True}]

    projections["Y"] = []
    for ent, meas in y_items:
        a = get_alias(ent)
        selects.append({
            **meas_expr(a, meas),
            "Name": f"{ent}.{meas}",
            "NativeReferenceName": meas,
        })
        projections["Y"].append({"queryRef": f"{ent}.{meas}"})

    if y2_items:
        projections["Y2"] = []
        for ent, meas in y2_items:
            a = get_alias(ent)
            selects.append({
                **meas_expr(a, meas),
                "Name": f"{ent}.{meas}",
                "NativeReferenceName": meas,
            })
            projections["Y2"].append({"queryRef": f"{ent}.{meas}"})

    order_by = []
    if sort_by_cat_asc:
        order_by.append({"Direction": 1, "Expression": col_expr(c_alias, cat_col)})
    elif sort_by_first_y_desc and y_items:
        e0, m0 = y_items[0]
        order_by.append({"Direction": 2, "Expression": meas_expr(get_alias(e0), m0)})

    proto = {
        "Version": 2,
        "From": [{"Name": alias, "Entity": ent, "Type": 0} for ent, alias in from_map.items()],
        "Select": selects,
    }
    if order_by:
        proto["OrderBy"] = order_by

    objects = {}
    if show_labels:
        objects["labels"] = [{"properties": {"show": lit("true")}}]
    if visual_type == "lineClusteredColumnComboChart":
        objects["lineStyles"] = [{"properties": {"showMarker": lit("true"), "strokeWidth": lit("3D")}}]
    if visual_type == "donutChart":
        objects["legend"] = [{"properties": {"show": lit("true"), "position": lit("'Right'")}}]

    sv = {
        "visualType": visual_type,
        "projections": projections,
        "prototypeQuery": proto,
        "drillFilterOtherVisuals": True,
        "hasDefaultSort": not sort_by_cat_asc,
        "objects": objects,
        "vcObjects": base_vc_objects(title),
    }
    return make_vc(seed, x, y, w, h, z, sv, filters=filters)


def make_table(seed, x, y, w, h, z, title, cols_and_measures, sort_entity, sort_measure):
    from_map = {}
    def get_alias(ent):
        if ent not in from_map:
            from_map[ent] = f"t{len(from_map)}"
        return from_map[ent]

    selects = []
    values_proj = []
    for kind, ent, prop in cols_and_measures:
        a = get_alias(ent)
        expr = col_expr(a, prop) if kind == "col" else meas_expr(a, prop)
        selects.append({**expr, "Name": f"{ent}.{prop}", "NativeReferenceName": prop})
        values_proj.append({"queryRef": f"{ent}.{prop}"})

    sa = get_alias(sort_entity)
    proto = {
        "Version": 2,
        "From": [{"Name": alias, "Entity": ent, "Type": 0} for ent, alias in from_map.items()],
        "Select": selects,
        "OrderBy": [{"Direction": 2, "Expression": meas_expr(sa, sort_measure)}],
    }
    sv = {
        "visualType": "tableEx",
        "projections": {"Values": values_proj},
        "prototypeQuery": proto,
        "drillFilterOtherVisuals": True,
        "objects": {
            "grid": [{"properties": {"gridHorizontal": lit("true"), "gridVertical": lit("false"), "rowPadding": lit("4D")}}]
        },
        "vcObjects": base_vc_objects(title),
    }
    return make_vc(seed, x, y, w, h, z, sv)


def make_section(ordinal, name_seed, display_name, visuals):
    return {
        "id": ordinal,
        "name": vid(name_seed),
        "displayName": display_name,
        "filters": "[]",
        "ordinal": ordinal,
        "visualContainers": visuals,
        "config": json.dumps({
            "objects": {
                "background": [{"properties": {"color": solid("#F4F6F9"), "transparency": lit("0D")}}]
            }
        }, separators=(",", ":")),
        "displayOption": 1,
        "width": 1280,
        "height": 720,
    }


def cancelled_filter():
    return [{
        "name": vid("filter_cancelled_1"),
        "expression": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": "Fact_Flights"}},
                "Property": "CANCELLED",
            }
        },
        "filter": {
            "Version": 2,
            "From": [{"Name": "f", "Entity": "Fact_Flights", "Type": 0}],
            "Where": [{
                "Condition": {
                    "In": {
                        "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": "CANCELLED"}}],
                        "Values": [[{"Literal": {"Value": "1L"}}]],
                    }
                }
            }],
        },
        "type": "Categorical",
        "howCreated": 1,
    }]


def build_report():
    # Page 1: Executive Overview
    p1_visuals = [
        make_banner("p1_hdr", 16, 10, 620, 52, 0, "AIRLINE FLIGHT DELAY ANALYTICS", "2015 Simulated US Carrier Operations (100,000 Clean Flight Records)"),
        make_slicer("p1_s_month", 648, 10, 150, 52, 100, "Dim_Date", "MONTH_NAME", "Month"),
        make_slicer("p1_s_air", 810, 10, 180, 52, 200, "Dim_Airline", "AIRLINE_NAME", "Airline"),
        make_slicer("p1_s_stat", 1002, 10, 130, 52, 300, "Fact_Flights", "FLIGHT_STATUS", "Status"),
        make_slicer("p1_s_per", 1144, 10, 120, 52, 400, "Fact_Flights", "SCHEDULED_DEPARTURE_PERIOD", "Period"),

        make_card("p1_k1", 16, 74, 240, 96, 500, "Fact_Flights", "Total Flights", "Total Flights", "#0F2744"),
        make_card("p1_k2", 268, 74, 240, 96, 600, "Fact_Flights", "On-Time Rate", "On-Time Rate", "#1AAB70"),
        make_card("p1_k3", 520, 74, 240, 96, 700, "Fact_Flights", "Delay Rate", "Delay Rate (15+ min)", "#D64550"),
        make_card("p1_k4", 772, 74, 240, 96, 800, "Fact_Flights", "Avg Arrival Delay (min)", "Avg Arrival Delay (min)", "#E89B2D"),
        make_card("p1_k5", 1024, 74, 240, 96, 900, "Fact_Flights", "Cancelled Flights", "Cancelled Flights", "#5B6B82"),

        make_chart(
            "p1_c_monthly", "lineClusteredColumnComboChart", 16, 182, 740, 256, 1000,
            "Monthly Flight Volume & Delay Rate",
            "Dim_Date", "MONTH_SHORT",
            [("Fact_Flights", "Total Flights")],
            y2_items=[("Fact_Flights", "Delay Rate")],
            sort_by_cat_asc=True,
            show_labels=False,
        ),
        make_chart(
            "p1_c_status", "donutChart", 768, 182, 496, 256, 1100,
            "Flight Outcome Breakdown",
            "Fact_Flights", "FLIGHT_STATUS",
            [("Fact_Flights", "Total Flights")],
            sort_by_first_y_desc=True,
            show_labels=True,
        ),
        make_chart(
            "p1_c_airline", "clusteredBarChart", 16, 450, 740, 256, 1200,
            "Arrival Delay Rate by Airline Carrier",
            "Dim_Airline", "AIRLINE_NAME",
            [("Fact_Flights", "Delay Rate")],
            sort_by_first_y_desc=True,
            show_labels=True,
        ),
        make_chart(
            "p1_c_sev", "clusteredColumnChart", 768, 450, 496, 256, 1300,
            "Flight Distribution by Delay Severity",
            "Fact_Flights", "DELAY_SEVERITY",
            [("Fact_Flights", "Total Flights")],
            sort_by_cat_asc=True,
            show_labels=True,
        ),
    ]

    # Page 2: Delay Drivers & Timing
    p2_visuals = [
        make_banner("p2_hdr", 16, 10, 680, 52, 0, "DELAY DRIVERS, TIMING & CANCELLATIONS", "Root Cause Attribution, Departure Hour Trends & Weekday Patterns"),
        make_slicer("p2_s_air", 708, 10, 200, 52, 100, "Dim_Airline", "AIRLINE_NAME", "Airline"),
        make_slicer("p2_s_month", 920, 10, 160, 52, 200, "Dim_Date", "MONTH_NAME", "Month"),
        make_slicer("p2_s_orig", 1092, 10, 172, 52, 300, "Dim_Airport", "AIRPORT_LABEL", "Origin Airport"),

        make_card("p2_k1", 16, 74, 303, 92, 400, "Fact_Delay_Reasons", "Total Cause Minutes", "Total Delay Cause Minutes", "#0F2744"),
        make_card("p2_k2", 331, 74, 303, 92, 500, "Fact_Flights", "Avg Delay When Delayed (min)", "Avg Delay When Delayed (min)", "#D64550"),
        make_card("p2_k3", 646, 74, 303, 92, 600, "Fact_Flights", "Avg Departure Delay (min)", "Avg Departure Delay (min)", "#E89B2D"),
        make_card("p2_k4", 961, 74, 303, 92, 700, "Fact_Flights", "Cancellation Rate", "Cancellation Rate", "#5B6B82"),

        make_chart(
            "p2_c_reason", "donutChart", 16, 178, 460, 260, 800,
            "Delay Minutes by Root Cause",
            "Fact_Delay_Reasons", "DELAY_REASON",
            [("Fact_Delay_Reasons", "Total Cause Minutes")],
            sort_by_first_y_desc=True,
            show_labels=True,
        ),
        make_chart(
            "p2_c_hour", "lineClusteredColumnComboChart", 488, 178, 776, 260, 900,
            "Delayed Flights & Delay Rate by Scheduled Departure Hour",
            "Fact_Flights", "SCHEDULED_DEPARTURE_HOUR",
            [("Fact_Flights", "Delayed Flights")],
            y2_items=[("Fact_Flights", "Delay Rate")],
            sort_by_cat_asc=True,
            show_labels=False,
        ),
        make_chart(
            "p2_c_dow", "clusteredColumnChart", 16, 450, 460, 256, 1000,
            "Delay Rate by Day of Week",
            "Dim_Date", "DAY_SHORT",
            [("Fact_Flights", "Delay Rate")],
            sort_by_cat_asc=True,
            show_labels=True,
        ),
        make_chart(
            "p2_c_mix", "hundredPercentStackedBarChart", 488, 450, 448, 256, 1100,
            "Delay Cause Mix by Carrier",
            "Dim_Airline", "AIRLINE",
            [("Fact_Delay_Reasons", "Total Cause Minutes")],
            series_entity="Fact_Delay_Reasons", series_col="DELAY_REASON",
            sort_by_cat_asc=True,
            show_labels=False,
        ),
        make_chart(
            "p2_c_canc", "clusteredBarChart", 948, 450, 316, 256, 1200,
            "Cancellation Reasons",
            "Fact_Flights", "CANCELLATION_REASON_DESC",
            [("Fact_Flights", "Cancelled Flights")],
            sort_by_first_y_desc=True,
            show_labels=True,
            filters=cancelled_filter(),
        ),
    ]

    # Page 3: Airports & Routes
    p3_visuals = [
        make_banner("p3_hdr", 16, 10, 680, 52, 0, "AIRPORT, ROUTE & GROUND OPERATIONS", "Origin vs Destination Delays, Taxi Times & Route Performance Table"),
        make_slicer("p3_s_air", 708, 10, 200, 52, 100, "Dim_Airline", "AIRLINE_NAME", "Airline"),
        make_slicer("p3_s_month", 920, 10, 160, 52, 200, "Dim_Date", "MONTH_NAME", "Month"),
        make_slicer("p3_s_sev", 1092, 10, 172, 52, 300, "Fact_Flights", "DELAY_SEVERITY", "Delay Severity"),

        make_card("p3_k1", 16, 74, 303, 92, 400, "Fact_Flights", "Avg Taxi-Out (min)", "Avg Taxi-Out (min)", "#1D6FD8"),
        make_card("p3_k2", 331, 74, 303, 92, 500, "Fact_Flights", "Avg Taxi-In (min)", "Avg Taxi-In (min)", "#00A6C0"),
        make_card("p3_k3", 646, 74, 303, 92, 600, "Fact_Flights", "Avg Distance (mi)", "Avg Route Distance (mi)", "#0F2744"),
        make_card("p3_k4", 961, 74, 303, 92, 700, "Fact_Flights", "Diverted Flights", "Diverted Flights", "#E89B2D"),

        make_chart(
            "p3_c_orig", "clusteredBarChart", 16, 178, 618, 260, 800,
            "Origin Airport Delay Rate",
            "Dim_Airport", "AIRPORT_LABEL",
            [("Fact_Flights", "Delay Rate")],
            sort_by_first_y_desc=True,
            show_labels=True,
        ),
        make_chart(
            "p3_c_dest", "clusteredBarChart", 646, 178, 618, 260, 900,
            "Destination Airport Delay Rate",
            "Dim_Airport", "AIRPORT_LABEL",
            [("Fact_Flights", "Dest Delay Rate")],
            sort_by_first_y_desc=True,
            show_labels=True,
        ),
        make_table(
            "p3_tbl_routes", 16, 450, 740, 256, 1000,
            "Route Operational Performance",
            [
                ("col", "Fact_Flights", "ROUTE"),
                ("col", "Fact_Flights", "ROUTE_CITY"),
                ("meas", "Fact_Flights", "Total Flights"),
                ("meas", "Fact_Flights", "Delayed Flights"),
                ("meas", "Fact_Flights", "Delay Rate"),
                ("meas", "Fact_Flights", "Avg Arrival Delay (min)"),
                ("meas", "Fact_Flights", "Avg Distance (mi)"),
            ],
            "Fact_Flights", "Delayed Flights",
        ),
        make_chart(
            "p3_c_taxi", "clusteredBarChart", 768, 450, 496, 256, 1100,
            "Avg Taxi-Out Time by Origin Airport (min)",
            "Dim_Airport", "AIRPORT_LABEL",
            [("Fact_Flights", "Avg Taxi-Out (min)")],
            sort_by_first_y_desc=True,
            show_labels=True,
        ),
    ]

    report_json = {
        "id": 0,
        "resourcePackages": [
            {
                "resourcePackage": {
                    "name": "SharedResources",
                    "type": 2,
                    "items": [{
                        "type": 202,
                        "path": "BaseThemes/CY24SU10.json",
                        "name": "CY24SU10",
                    }],
                    "disabled": False,
                }
            },
            {
                "resourcePackage": {
                    "name": "RegisteredResources",
                    "type": 1,
                    "items": [{
                        "type": 201,
                        "path": "AirlineAviationTheme.json",
                        "name": "AirlineAviationTheme.json",
                    }],
                    "disabled": False,
                }
            },
        ],
        "sections": [
            make_section(0, "page_exec", "Executive Overview", p1_visuals),
            make_section(1, "page_drivers", "Delay Drivers & Timing", p2_visuals),
            make_section(2, "page_airports", "Airports & Routes", p3_visuals),
        ],
        "config": json.dumps({
            "version": "5.59",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU10", "version": "5.64", "type": 2},
                "customTheme": {"name": "AirlineAviationTheme.json", "version": "5.64", "type": 1},
            },
            "activeSectionIndex": 0,
            "defaultDrillFilterOtherVisuals": True,
            "linguisticSchemaSyncVersion": 2,
            "settings": {
                "useNewFilterPaneExperience": True,
                "allowChangeFilterTypes": True,
                "useStylableVisualContainerHeader": True,
                "queryLimitOption": 6,
                "exportDataMode": 1,
                "useDefaultAggregateDisplayName": True,
                "useEnhancedTooltips": True,
            },
            "objects": {
                "section": [{"properties": {"verticalAlignment": lit("'Top'")}}],
                "outspacePane": [{"properties": {"expanded": lit("false")}}],
            },
        }, separators=(",", ":")),
        "layoutOptimization": 0,
    }

    out_path = os.path.join(RPT_DIR, "report.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report_json, f, indent=2)
    print(f"Generated 3-page report.json ({len(p1_visuals) + len(p2_visuals) + len(p3_visuals)} visuals) at {out_path}")


if __name__ == "__main__":
    build_report()
