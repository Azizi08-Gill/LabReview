"""Self-contained HTML view of a LabReview report. No external resources."""
from html import escape
import json


def value(item):
    if item is None:
        return '<em>Absent</em>'
    if isinstance(item, dict):
        item = json.dumps(item, ensure_ascii=False, sort_keys=True)
    if not item.strip():
        return '<em>Blank</em>'
    return '<code>' + escape(item) + '</code>'


def names(items):
    return ", ".join(escape(x) for x in items) or "—"


def row(item, projects, status, detail, tone, note):
    key = escape(item["site"]) + " / " + escape(item["code"])
    sub = escape(item["code_system"]) + " · " + escape(item["component"])
    links = escape(json.dumps(projects))
    return (f'<tr data-links="{links}" data-status="{escape(status)}">'
            f'<td><b>{key}</b><small>{sub}</small></td><td>{detail}</td>'
            f'<td>{names(projects)}</td><td><span class="{tone}">{escape(status)}</span>'
            f'<small>{note}</small></td></tr>')


def change_row(item):
    route = item["route"]
    label, tone = {"approved": ("Approved", "ok"), "review": ("Review", "alert"),
                   "unlinked": ("Unlinked", "warn"),
                   "method_opt_out": ("Opted out", "plain")}[route]
    field = item["field"]
    title = {"unknown_new": "Absent in partial update",
             "unknown_old": "Absent in partial baseline",
             "missing": "Missing record", "added": "Added record"}.get(
                 item["event"], field.capitalize())
    delta = value(item["before"]) + ' <i>→</i> ' + value(item["after"])
    if field == "record":
        delta = f"<details><summary>View record</summary>{delta}</details>"
    note = ""
    if route == "approved":
        rule = item["approval"]
        note = escape(rule["reason"]) + " · expires " + escape(rule["expires"])
    elif route == "unlinked":
        note = "Check ownership"
    elif route == "review" and item["review_projects"] != item["projects"]:
        note = "Review by " + names(item["review_projects"])
    return row(item, item["projects"], label, f"<b>{escape(title)}</b> {delta}", tone, note)


def unit_row(item):
    result = item["result"].replace("_", " ").capitalize()
    note = (f'Allowed: {names(item["allowed"])}<br>Excluded: {names(item["excluded"])}')
    return row(item, [item["project"]], "Review" if item["review"] else "No flag",
               value(item["actual"]) + f"<small>{note}</small>",
               "alert" if item["review"] else "ok", escape(result))


def panel(title, heading, rows, explanation):
    content = "".join(rows)
    return f"""<section>
<h2>{title}</h2><p>{explanation}</p>
<table><thead><tr><th>Site / code</th><th>{heading}</th><th>Linked studies</th>
<th>Disposition</th></tr></thead><tbody>{content}</tbody></table>
<p class="empty" {'hidden' if content else ''}>{"No matching rows." if content else "No entries in this section."}</p>
</section>"""


def render(report):
    cfg = report["inputs"]
    counts = report["counts"]
    units = report.get("unit_checks")
    gaps = report["unmatched_dependencies"]
    projects = {p for item in report["ledger"] + gaps for p in item["projects"]}
    coverage = "Unit rules were not checked. Use --check-units to include them."
    if units:
        projects.update(item["project"] for item in units["items"])
        c = units["counts"]
        coverage = (f'{c["checked"]} study links checked. {c["links_without_rules"]} links '
                    'have no rules. Checks use the current catalog, including unchanged entries.')
    metrics = [("Catalog changes", counts["total"], "All changed fields and records"),
               ("Study assignments", counts["review_assignments"],
                f'{counts["review"]} changes to review · {counts["unlinked"]} unlinked'),
               ("Unit flags", units["counts"]["review"] if units else "—",
                f'Across {units["counts"]["checked"]} checks' if units else "Not checked"),
               ("Unmatched keys", len(gaps), "Missing in both snapshots")]
    cards = "".join(f"<div>{label}<strong>{count}</strong><small>{note}</small></div>"
                    for label, count, note in metrics)
    alerts = "".join(f"<aside>{escape(msg)}</aside>" for msg in report["warnings"])
    options = "".join(f'<option value="{escape(p)}">{escape(p)}</option>' for p in sorted(projects))
    panels = [
        panel("Catalog changes", "Before and after", map(change_row, report["ledger"]),
              "Each assignment pairs one change with one study asked to review it. "
              "The study filter includes all links, even opt-outs."),
        panel("Unit checks", "Current unit and rules",
              map(unit_row, units["items"] if units else []), coverage),
        panel("Unmatched keys", "Finding",
              (row(r, r["projects"], "Unmatched", "Neither snapshot contains this key",
                   "warn", "Verify scope and project links") for r in gaps),
              "A missing key does not establish retirement. These rows are outside the change count.")
    ]
    def snapshot(side):
        meta = cfg[side]
        return escape(meta["date"]) + (" (partial)" if not meta["complete"] else "")

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>LabReview | {escape(cfg['scope'])}</title><style>{CSS}</style></head>
<body><header><div><b><svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true">
<rect width="32" height="32" rx="9" fill="#69ead2"/><path d="M11 6h10m-8 0v8L7 24q0 2 2 2h14q2 0 2-2l-6-10V6M11 19h10" fill="none" stroke="#10354a" stroke-width="2" stroke-linecap="round"/></svg>LabReview</b>
<span>Offline report</span></div></header>
<main><div class="intro"><div><h1>Catalog review</h1><p>{escape(cfg['scope'])} · Project list dated {escape(cfg['manifest_date'])}</p></div>
<b>{snapshot("old")} <i>→</i> {snapshot("new")}</b></div>
<div class="metrics">{cards}</div>{alerts}
<nav hidden aria-label="Report sections">
<button>Catalog changes</button><button>Unit checks</button><button>Unmatched keys</button></nav>
<div id="tools" hidden>
<input type="search" placeholder="Search codes, units or studies" aria-label="Search current section">
<select id="project" aria-label="Linked study"><option value="">All studies</option>{options}</select>
<select id="status" aria-label="Disposition"></select><button id="clear">Reset</button>
<output aria-live="polite"></output></div>
{''.join(panels)}
<footer>Research prototype. Counts above cover the full report. Study links come from the supplied project list.
Unit checks use literal text without conversion. Do not use for clinical decisions.
This file contains the displayed metadata, including filtered rows.</footer></main>
<script>{JS}</script></body></html>"""


CSS = """
*{box-sizing:border-box} [hidden]{display:none!important}
body{margin:0;background:#f4f7fa;color:#162f43;font:15px/1.5 system-ui,sans-serif;overflow-wrap:anywhere}
header{background:#102e42;color:white}header div,main{width:min(1140px,93%);margin:auto}
header div,.intro,header b,#tools,nav{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header div,.intro{justify-content:space-between}header div{height:66px}header b{font-size:21px;letter-spacing:-.6px}
header span{color:#9ee5db;font-size:13px}h1{letter-spacing:-1px;margin:0;font-size:32px}
.intro{margin:26px 0 20px}.intro b{font-size:14px;font-variant-numeric:tabular-nums}
i{font-style:normal;color:#098376;margin:0 5px}p,small,footer{color:#506579}
p{margin:0;font-size:14px}small{display:block;font-size:13px;margin-top:3px}
.metrics,section{background:white;border:1px solid #dae3eb;border-radius:14px;overflow:hidden}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);margin-bottom:16px}
.metrics div{padding:16px 22px;font-size:14px;font-weight:600;border-left:1px solid #e2e9ef}
.metrics div:first-child{border:0}.metrics small{font-weight:400}strong{display:block;font-size:32px;line-height:1.25;letter-spacing:-1px}
.metrics div:nth-child(2) strong{color:#a33b28}.metrics div:nth-child(3) strong{color:#086f65}
aside{background:#fff3d8;color:#7e4d05;margin-top:6px;border-radius:7px;padding:10px 16px;font-size:14px}
nav{margin:22px 0 15px;border-bottom:1px solid #d1dee6;gap:18px}
button,input,select{background:white;border:1px solid #cad6df;border-radius:8px;color:inherit;font:inherit;font-size:14px;padding:9px 13px;max-width:100%}
button,summary,select{cursor:pointer}button{font-weight:600}button:hover{color:#006458;background:#e0f3f1}
nav button{background:transparent;border:0;border-radius:0;padding:10px 3px;border-bottom:3px solid transparent}
button[aria-pressed=true]{border-color:#06887a;color:#006c60}
:focus-visible{outline:3px solid #008f85;outline-offset:2px}
#tools{gap:8px}input{width:285px}output{margin-left:auto;font-size:13px;color:#526478}
section{margin-top:14px}h2{font-size:19px;margin:16px 18px 3px}section p{margin:0 18px 15px}
table{border-collapse:collapse;width:100%;table-layout:fixed;font-size:14px}
th,td{text-align:left;padding:13px 18px;border-top:1px solid #e2e9ef;vertical-align:top}
th{background:#ebf1f5;color:#415d71;font-size:13px}
th:first-child{width:18%}th:nth-child(2){width:36%}th:nth-child(3){width:21%}
tbody tr:hover{background:#f7fafb}td b{margin-right:8px}td span{display:inline-block;padding:3px 10px;border-radius:12px;font-size:12px;font-weight:650}
.alert{background:#ffebe5;color:#97321d}.warn{background:#fff1cd;color:#824f05}
.ok{color:#09655b;background:#daf4ed}.plain,code{background:#edf1f6;color:#364d64}
code{padding:2px 5px;font-size:13px;white-space:pre-wrap;border-radius:4px}summary{color:#006c60}
.empty{text-align:center;padding:20px}footer{font-size:13px;padding:18px 0 40px}
@media(max-width:760px){
.metrics{grid-template-columns:repeat(2,1fr)}.metrics div{padding:12px;border:1px solid #eef2f6}
nav{gap:6px}nav button{font-size:12px}input{width:100%}output{width:100%}
thead{display:none}table,tbody,tr,td{display:block}tr{border-top:1px solid #cedae3;padding:10px 0}
td{border:0;padding:4px 14px}td:first-child small{display:inline}td:nth-child(3):before{content:"Studies: ";color:#516476}
.intro b{font-size:12px}.intro{gap:6px}h1{font-size:27px}}
@media print{nav,#tools,header span{display:none!important}tr{break-inside:avoid}}
"""

JS = """
const one = s => document.querySelector(s);
const sections = [...document.querySelectorAll('section')];
const buttons = [...document.querySelectorAll('nav button')];
const statusFilter = one('#status'), project = one('#project'), query = one('input');
let rows, active;
function filter() {
  const term = query.value.trim().toLowerCase();
  let count = 0;
  for (const entry of rows) {
    const show = (!project.value || entry.links.includes(project.value))
      && (!statusFilter.value || entry.row.dataset.status === statusFilter.value)
      && (!term || entry.text.includes(term));
    entry.row.hidden = !show;
    if (show) count++;
  }
  active.querySelector('.empty').hidden = count > 0;
  one('output').textContent = count + ' of ' + rows.length + ' rows';
}
function selectSection(index) {
  active = sections[index];
  sections.forEach((s,i) => { s.hidden = i !== index; });
  buttons.forEach((b,i) => b.setAttribute('aria-pressed', String(i === index)));
  rows = [...active.querySelectorAll('tbody tr')].map(row => ({
    row, links: JSON.parse(row.dataset.links),
    text: [...row.cells].map(c => c.textContent).join(' ').toLowerCase()
  }));
  statusFilter.replaceChildren(new Option('All dispositions',''));
  for(const status of new Set(rows.map(r => r.row.dataset.status))) {
    statusFilter.add(new Option(status,status));
  }
  filter();
}
buttons.forEach((b,i) => b.onclick = () => selectSection(i));
query.oninput = project.onchange = statusFilter.onchange = filter;
one('#clear').onclick = () => {
  query.value = project.value = statusFilter.value = '';
  filter();
};
selectSection(0);
one('nav').hidden = one('#tools').hidden = false;
"""
