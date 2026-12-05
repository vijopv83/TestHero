"""Offline coverage report; aggregate-only export removes private identifiers."""
import csv
import html
import json
import os
from collections import Counter


def aggregate(report):
    if report.get("status") == "NOT ASSESSED":
        return {"status":"NOT ASSESSED"}
    return {"assessment":report["assessment"],"metrics":report["metrics"],
            "scope_complete_within_inventory":report["scope_complete_within_inventory"],
            "scope_current":report["scope_current"],"unknown_scenarios":report["unknown_scenarios"],
            "excluded_scenarios":report["excluded_scenarios"],
            "gaps_by_type":dict(Counter(x["type"] for x in report["gaps"])),
            "note":"Aggregate-only; known scope, not release approval."}


def render(report,public=False):
    d=aggregate(report) if public else report
    esc=lambda x: html.escape(str(x),quote=True)
    def table(head, rows):
        return "<table><thead><tr>"+"".join("<th>"+esc(x)+"</th>" for x in head)+"</tr></thead><tbody>"+"".join("<tr>"+"".join("<td>"+esc(v)+"</td>" for v in row)+"</tr>" for row in rows)+"</tbody></table>"
    sections=["<h1>Business coverage</h1><p>"+esc(d.get("assessment",d.get("status")))+"</p>"]
    if d.get("status")!="NOT ASSESSED":
        sections.append("<p>Reviewed scope current: "+esc(d["scope_current"])+" · Known inventory complete: "+esc(d["scope_complete_within_inventory"])+"</p>")
        sections.append("<p>Unknown scenarios: "+esc(d["unknown_scenarios"])+" · Excluded scenarios: "+esc(d["excluded_scenarios"])+"</p>")
        sections.append(table(["Scope","Metric","Covered","Applicable","Percent"],[(scope,metric,v["covered"] if v["covered"] is not None else "Not assessed",v["total"],str(v["percent"])+"%" if v["percent"] is not None else "—") for scope,ms in d["metrics"].items() for metric,v in ms.items()]))
        if public:
            sections.append("<h2>Gap counts</h2>"+table(["Type","Count"],d["gaps_by_type"].items()))
        else:
            sections.append("<p>Map revision "+esc(d["revision"])+" · Build "+esc(d["build"] or "Not selected")+" · Profile "+esc(d["profile"] or "Default")+"</p>")
            sections.append("<h2>Business hierarchy</h2>"+table(["ID","Type","Parent","Title"],[(n["id"],n["type"],n["parent_id"] or "",n["title"]) for n in d["nodes"]]))
            sections.append("<h2>Use cases</h2>"+table(["ID","Use case","Applicability","Design","Automation","Execution","Verified"],[(x["id"],x["title"],x["applicability"],x["design"],x["automation"],x["execution"],x["verified"]) for x in d["use_cases"]]))
            sections.append("<h2>Scenarios</h2>"+table(["ID","Use cases","Scenario","Risk","Applicability","Design","Verified"],[(x["id"],", ".join(x["use_case_ids"]),x["title"],x["risk"],x["applicability"],x["design"],x["verified"]) for x in d["scenarios"]]))
            sections.append("<h2>Obligations</h2>"+table(["ID","Scenario","Expected outcome","Risk","Status","Missing components"],[(x["id"],x["scenario_id"],x["expected"],x["risk"],x["status"],", ".join(x["missing_components"])) for x in d["obligations"]]))
            sections.append("<h2>Traceability</h2>"+table(["Obligation","Component","Case","Assertion","Decision","Stale","Executed","Verified"],[(x["obligation_id"],x["component"],x["case_id"],x["assertion"],x["decision"],x["stale"],x["executed"],x["verified"]) for x in d["mappings"]]))
            if d["build"]:
                sections.append("<h2>Run evidence</h2>"+table(["Case","Assertion","Dataset","Run","Outcome","Executed","Verified"],[(x["case_id"],x["assertion"],a["dataset"],a["run"],a["status"],a["executed"],a["verified"]) for x in d["mappings"] for a in x["attempts"]]))
            sections.append("<h2>Coverage by dimension</h2>"+table(["Dimension","Value","Metric","Covered","Applicable","Percent"],[(dim,label,metric,v["covered"],v["total"],v["percent"]) for dim,groups in d["dimensions"].items() for label,ms in groups.items() for metric,v in ms.items()]))
            sections.append("<h2>Gap backlog</h2>"+table(["Risk","Type","ID","Detail","Disposition","Owner"],[(x["risk"],x["type"],x["id"] or "",x["detail"],(x["disposition"] or {}).get("decision","open"),(x["disposition"] or {}).get("owner","unassigned")) for x in d["gaps"]]))
    sections.append("<p>"+esc(d.get("note",""))+"</p>")
    return """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>TestHero Business Coverage</title><style>body{font:16px system-ui,sans-serif;color:#142132;background:#fff;margin:24px auto;padding:0 16px;max-width:1200px}h1,h2{color:#17375e}table{border-collapse:collapse;width:100%;display:block;overflow:auto;margin:16px 0}td,th{text-align:left;padding:9px 12px;border-bottom:1px solid #d9e1eb;vertical-align:top;overflow-wrap:anywhere}th{background:#edf3f9}td{min-width:90px}p{line-height:1.5}@media print{table{display:table}body{max-width:none;margin:0;font-size:11px}}</style><body>"""+ "".join(sections)+"</body></html>"


def export(report,out,fmt="html",public=False,confirm_private=False):
    if not public and not confirm_private: raise ValueError("Confirm private export")
    if public and fmt=="csv": raise ValueError("Public export supports aggregate HTML or JSON only")
    if fmt not in ("html","json","csv"): raise ValueError("Unknown report format")
    fd=os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w",encoding="utf-8",newline="") as f:
        if fmt=="html": f.write(render(report,public))
        elif fmt=="json": json.dump(aggregate(report) if public else report,f,indent=2);f.write("\n")
        else:
            w=csv.writer(f);w.writerow(["obligation","component","case","case_revision","assertion","decision","stale","adequate","executed","verified"])
            def safe(v):
                s="" if v is None else str(v)
                return "'"+s if s.lstrip().startswith(("=","+","-","@")) or s.startswith(("\t","\r","\n")) else s
            for x in report.get("mappings",[]):
                w.writerow([safe(x[k]) for k in ("obligation_id","component","case_id","case_revision","assertion","decision","stale","adequate","executed","verified")])
    return {"output":str(out),"private":not public,"format":fmt}
