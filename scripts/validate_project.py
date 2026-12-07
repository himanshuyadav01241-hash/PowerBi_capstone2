import json
import os

PROJ = r"C:\Users\Admin\.gemini\antigravity\scratch\airline-delay-powerbi-dashboard"
model = json.load(open(os.path.join(PROJ, "AirlineDelayDashboard.SemanticModel", "model.bim"), encoding="utf-8"))
report = json.load(open(os.path.join(PROJ, "AirlineDelayDashboard.Report", "report.json"), encoding="utf-8"))

for rel in [
    "AirlineDelayDashboard.pbip",
    "AirlineDelayDashboard.SemanticModel/definition.pbism",
    "AirlineDelayDashboard.SemanticModel/.platform",
    "AirlineDelayDashboard.SemanticModel/.pbi/editorSettings.json",
    "AirlineDelayDashboard.SemanticModel/diagramLayout.json",
    "AirlineDelayDashboard.Report/definition.pbir",
    "AirlineDelayDashboard.Report/.platform",
    "AirlineDelayDashboard.Report/StaticResources/RegisteredResources/AirlineAviationTheme.json",
    "AirlineDelayDashboard.Report/StaticResources/SharedResources/BaseThemes/CY24SU10.json",
]:
    p = os.path.join(PROJ, rel)
    assert os.path.exists(p), f"Missing: {p}"
    json.load(open(p, encoding="utf-8"))
print("All PBIP JSON config and theme files validated!")

tables = {}
for t in model["model"]["tables"]:
    cols = {c["name"] for c in t.get("columns", [])}
    meas = {m["name"] for m in t.get("measures", [])}
    tables[t["name"]] = (cols, meas)
    # Check sortByColumn exists
    for c in t.get("columns", []):
        if "sortByColumn" in c:
            assert c["sortByColumn"] in cols, f"Invalid sortByColumn {c['sortByColumn']} in {t['name']}"

# Check relationships
for r in model["model"]["relationships"]:
    assert r["fromTable"] in tables and r["fromColumn"] in tables[r["fromTable"]][0], f"Bad rel from: {r}"
    assert r["toTable"] in tables and r["toColumn"] in tables[r["toTable"]][0], f"Bad rel to: {r}"
print(f"Model validated: {len(tables)} tables, {sum(len(v[1]) for v in tables.values())} measures, {len(model['model']['relationships'])} relationships")

missing = []
for sec in report["sections"]:
    boxes = []
    for vc in sec["visualContainers"]:
        x, y, w, h = vc["x"], vc["y"], vc["width"], vc["height"]
        assert 0 <= x and 0 <= y and x + w <= 1280 and y + h <= 720, f"Out of bounds in {sec['displayName']}: {(x, y, w, h)}"
        for bx, by, bw, bh, bname in boxes:
            if not (x + w <= bx or bx + bw <= x or y + h <= by or by + bh <= y):
                raise AssertionError(f"Overlap in {sec['displayName']}: {(x, y, w, h)} vs {(bx, by, bw, bh)}")
        cfg = json.loads(vc["config"])
        boxes.append((x, y, w, h, cfg["name"]))
        sv = cfg["singleVisual"]
        pq = sv.get("prototypeQuery", {})
        alias_map = {f["Name"]: f["Entity"] for f in pq.get("From", [])}
        for sel in pq.get("Select", []):
            if "Column" in sel:
                ent = alias_map[sel["Column"]["Expression"]["SourceRef"]["Source"]]
                prop = sel["Column"]["Property"]
                if ent not in tables or prop not in tables[ent][0]:
                    missing.append((sec["displayName"], sv["visualType"], "Col", ent, prop))
            elif "Measure" in sel:
                ent = alias_map[sel["Measure"]["Expression"]["SourceRef"]["Source"]]
                prop = sel["Measure"]["Property"]
                if ent not in tables or prop not in tables[ent][1]:
                    missing.append((sec["displayName"], sv["visualType"], "Meas", ent, prop))
    print(f"Page '{sec['displayName']}': {len(boxes)} visuals, 0 overlaps, all inside 1280x720")

assert not missing, f"Missing model refs: {missing}"
print("ALL VALIDATION CHECKS PASSED!")
