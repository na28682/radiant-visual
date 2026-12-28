"""Assemble the final self-contained HTML page. Standard library only."""
import datetime
from . import flow, venn, bars
from .. import core, review
from ..callouts import balloons
from .svgkit import esc

# Tab icon: a cheerful fuel cell with its electron. Inline, so saved pages stay self-contained.
FAVICON = ('<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,'
           '%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 64 64%22%3E%3Cpath d=%22M32 5l23 13.500v27L32 59 9 45.500v-27z%22 fill=%22%234cc9ff%22 stroke=%22%23062338%22 stroke-width=%225%22 stroke-linejoin=%22round%22/%3E%3Cpath d=%22M32 11l17.500 10.300v8Q32 20 14.500 29.300v-8z%22 fill=%22%23c9f0ff%22/%3E%3Ccircle cx=%2223.500%22 cy=%2233%22 r=%224.600%22 fill=%22%23062338%22/%3E%3Ccircle cx=%2240.500%22 cy=%2233%22 r=%224.600%22 fill=%22%23062338%22/%3E%3Cpath d=%22M22 42q10 9 20 0%22 fill=%22none%22 stroke=%22%23062338%22 stroke-width=%224.500%22 stroke-linecap=%22round%22/%3E%3Ccircle cx=%2254%22 cy=%2211%22 r=%228%22 fill=%22%23ffb01f%22 stroke=%22%23062338%22 stroke-width=%224%22/%3E%3C/svg%3E">')

CSS = """
.ill{margin:0}.shot{position:relative}.shot img{display:block}.shot .bal{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}.nobal .bal{display:none}
.rev{margin:14px 0 0;padding:11px 15px;border-radius:10px;font-size:14px;background:#fff7ed;color:#7c2d12;border:1px solid #fed7aa}.rev.ok{background:#f0fdf4;color:#14532d;border-color:#bbf7d0}.rev ul{margin:6px 0;padding-left:20px}.rev small{display:block;opacity:.85;font-size:12.5px}
.files{display:flex;flex-wrap:wrap;gap:8px 16px;align-items:center;margin:12px 0 0;font-size:14px}.files a{color:#075985;font-weight:600}.files span{color:var(--mut);font-size:13px}.sw{display:inline-block;width:12px;height:12px;border-radius:3px;margin-right:7px;vertical-align:-1px;border:1px solid rgba(0,0,0,.25)}.cad:empty{display:none}.sheet{margin-top:14px;font-size:14px}
.parts{margin-top:16px;overflow-x:auto;font-size:14px}.parts table{margin-top:6px;min-width:640px}.basis{white-space:nowrap;font-size:12.5px;font-weight:600;color:#b45309}.basis.paper{color:#15803d}.made{margin-top:14px;font-size:14px}.made ul{margin:4px 0 0;padding-left:20px;color:#334155}.scene{margin-top:12px;font-size:13.5px}.scene p{color:#334155;max-width:85ch;margin:6px 0 0}details.exact{margin-top:10px}details.exact>summary{font-weight:600;margin-bottom:8px}.ill img{width:100%;border-radius:10px;border:1px solid var(--line)}.ill figcaption{color:var(--mut);font-size:12px;margin-top:4px}
:root{--ink:#0f172a;--mut:#64748b;--line:#e2e8f0;--bg:#f8fafc;--card:#fff;--acc:#2563eb;--ok:#15803d;--warn:#b45309}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 Inter,'Segoe UI',Helvetica,Arial,sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:28px 20px 60px}
header.hero{background:linear-gradient(135deg,#0f172a,#1e3a8a);color:#fff;border-radius:18px;padding:28px 30px}
header.hero h1{margin:0 0 6px;font-size:26px;line-height:1.25}
.meta{color:#cbd5e1;font-size:13.5px}
.chips{margin:12px 0 0;display:flex;flex-wrap:wrap;gap:8px}
.chip{background:rgba(255,255,255,.14);border-radius:999px;padding:3px 11px;font-size:12.5px}
.summary{margin:16px 0 0;font-size:16px;max-width:860px;color:#e2e8f0}
.facts{display:flex;flex-wrap:wrap;gap:12px;margin:18px 0 6px}
.fact{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px;flex:1 1 200px;min-width:190px}
.fact .v{font-size:22px;font-weight:750;color:var(--acc);line-height:1.2}
.fact .l{font-size:13px;color:var(--ink);font-weight:600;margin-top:3px}
.fact .n{font-size:12.5px;color:var(--mut);margin-top:2px}
.notice{margin:14px 0;padding:10px 14px;border-radius:10px;background:#fff7ed;border:1px solid #fed7aa;color:#7c2d12;font-size:13.5px}
.ground{margin:10px 0 4px;font-size:13.5px;color:var(--mut)}
.ground b.ok{color:var(--ok)} .ground b.warn{color:var(--warn)}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:18px}
.panel{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 20px 14px;grid-column:span 2}
.panel.half{grid-column:span 1}
.panel h2{margin:0;font-size:18px}
.cap{margin:4px 0 12px;color:var(--mut);font-size:14px}
.vis{overflow-x:auto;text-align:center}
.vis svg{display:inline-block}
table.t{border-collapse:collapse;width:100%;font-size:14px}
table.t th{background:#f1f5f9;text-align:left;padding:8px 10px;border-bottom:2px solid var(--line);font-size:13px}
table.t td{padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
table.t tr.diff td{background:#fffbeb}
table.t tr.diff td:first-child{border-left:4px solid #f59e0b}
.steps{display:flex;flex-wrap:wrap;gap:12px}
.step{flex:1 1 190px;border:1px solid var(--line);border-radius:12px;padding:12px 14px;background:#f8fafc;position:relative}
.step .n{width:26px;height:26px;border-radius:50%;background:var(--acc);color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;margin-bottom:6px;font-size:13px}
.step .h{font-weight:650;margin-bottom:2px}.step .x{font-size:13.5px;color:#334155}
.src{margin-top:10px;padding-top:8px;border-top:1px dashed var(--line);font-size:12.5px;color:var(--mut)}
.pill{display:inline-block;background:#eff6ff;color:#1d4ed8;border-radius:999px;padding:1px 9px;margin:0 4px 3px 0;font-size:12px;font-weight:600}
.badge{font-weight:650}.badge.ok{color:var(--ok)}.badge.warn{color:var(--warn)}
details{margin-top:6px}summary{cursor:pointer;color:#334155}
.q{margin:6px 0;padding:6px 10px;border-left:3px solid var(--line);background:#f8fafc;font-size:12.5px;color:#334155}
.q.exact,.q.close{border-left-color:#16a34a}.q.missing,.q.wrong_page{border-left-color:#d97706}
footer{margin-top:26px;color:var(--mut);font-size:12.5px}
@media (max-width:820px){.grid{grid-template-columns:1fr}.panel,.panel.half{grid-column:span 1}}
@media print{body{background:#fff}.panel{break-inside:avoid}.src details{display:none}}
"""

STATUS_ICON = {"exact": "✓", "close": "≈", "wrong_page": "↔", "missing": "!"}
STATUS_TXT = {"exact": "found", "close": "close match", "wrong_page": "found on another page", "missing": "not found"}


def _table(p):
    cols = p["columns"]
    h = "".join(f"<th>{esc(c)}</th>" for c in cols)
    rows = ""
    for r in p["rows"]:
        cells, diff = (r["cells"], r.get("diff")) if isinstance(r, dict) else (r, False)
        rows += f'<tr class="{"diff" if diff else ""}">' + "".join(f"<td>{esc(c)}</td>" for c in cells) + "</tr>"
    return f'<table class="t"><thead><tr>{h}</tr></thead><tbody>{rows}</tbody></table>'


def _steps(p):
    return '<div class="steps">' + "".join(
        f'<div class="step"><div class="n">{i + 1}</div><div class="h">{esc(s.get("title", ""))}</div>'
        f'<div class="x">{esc(s.get("text", ""))}</div></div>' for i, s in enumerate(p["items"])) + "</div>"


def _source_footer(p):
    ev = p.get("evidence", [])
    pills = []
    for e in ev:
        lab = (f'{e["source"]} ' if e.get("source") else "") + f'p.{e.get("page")}' + (f' · {e["figure"]}' if e.get("figure") else "")
        if lab not in pills:
            pills.append(lab)
    n_ok = sum(1 for e in ev if e.get("status") in ("exact", "close"))
    cls = "ok" if ev and n_ok == len(ev) else "warn"
    txt = f'{n_ok} of {len(ev)} source excerpts matched the parsed paper' if ev else "no source excerpts"
    warn = ""
    if p.get("unsupported_numbers"):
        warn = f' · <span class="badge warn">numbers not in excerpts: {esc(", ".join(p["unsupported_numbers"]))}</span>'
    det = "".join(
        f'<div class="q {e.get("status", "")}"><b>{STATUS_ICON.get(e.get("status"), "?")} '
        f'p.{e.get("page")}</b> · {STATUS_TXT.get(e.get("status"), "unchecked")} — “{esc(e.get("quote", ""))}”</div>'
        for e in ev)
    return (f'<div class="src">Sources: {"".join(f"<span class=pill>{esc(x)}</span>" for x in pills)} '
            f'<span class="badge {cls}">{txt}</span>{warn}'
            f'<details><summary>Show excerpts</summary>{det}</details></div>')


def _shot(p, ill):
    """The picture, with the numbered callouts that the app lays over it (see review.py for the points)."""
    pts = {int(k): (v[0], v[1] * 0.75) for k, v in ((ill.get("review") or {}).get("points") or {}).items()}
    over = f'<svg class="bal" viewBox="0 0 1000 750" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">{balloons(pts)}</svg>' if pts else ""
    return f'<div class="shot"><img src="{esc(ill["data_uri"])}" alt="{esc(p["title"])}">{over}</div>'


def _review(p, ill):
    r = ill.get("review")
    if not r:
        return ""
    head, items = review.findings(p, r)
    return (f'<div class="rev {"ok" if r.get("clean") else "warn"}"{"" if r.get("clean") else " data-fix=1"}><b>Picture check: {esc(head)}</b>'
            + (f'<ul>{"".join(f"<li>{esc(x)}</li>" for x in items)}</ul>' if items else "")
            + '<small>An AI model read the picture back and the app compared it with the request. It can miss things.</small></div>')


def _dims(p):
    if not p.get("key_dims"):
        return ""
    rows = ""
    for d in p["key_dims"]:
        fits = "" if p["type"] == "lattice" else "<td>" + ("-" if d.get("built") is None else f'{d["built"]:g} mm' + ("" if d.get("fits") is not False else ' <span class="basis">differs</span>')) + "</td>"
        rows += (f'<tr><td>{esc(d["name"])}</td><td>{esc(d["as_written"])}</td>{fits}<td><span class="basis {esc(d.get("basis", "assumed"))}">'
                 f'{"In the quotes" if d.get("basis") == "paper" else "Assumed"}</span></td></tr>')
    return ('<div class="parts"><b>Key dimensions</b><table class="t"><thead><tr><th>Dimension</th><th>As written</th>'
            + ("" if p["type"] == "lattice" else "<th>Measured on the model</th>") + f"<th>Basis</th></tr></thead><tbody>{rows}</tbody></table></div>")


def _model(p):
    """A built model. The chat window puts a 3D view into .cad; a saved page shows the drawing sheet."""
    m = p.get("model") or {}
    link = lambda name, text: f'<a href="/models/{esc(m.get("key", ""))}/{name}" download="{esc(p["id"])}-{name}">{text}</a>'
    items = "".join(f"<li>{esc(x)}</li>" for x in p.get("imagined", []))
    made = f'<div class="made"><b>Assumptions, not from the papers</b><ul>{items}</ul></div>' if items else ""
    if p["type"] == "lattice":
        got = [c for c in core.counts(p) if c["stated"] is not None]
        bad = [c for c in got if c["stated"] != c["drawn"]]
        say = "".join(f'<li>{esc(c["name"])}: {c["drawn"]} drawn, {c["stated"]} stated</li>' for c in bad or got)
        check = (f'<div class="rev {"warn" if bad else "ok"}"><b>Pin count check: {str(len(bad)) + " to look at" if bad else "the drawing matches the stated counts"}</b>'
                 f'<ul>{say}</ul></div>') if got else ""
        return (f'<div class="vis">{core.render(p)}</div><p class="files">{link("openmc_model.py", "OpenMC model (.py)")}'
                f'<span>Its materials are typical values. Replace them before any calculation.</span></p>{check}{_dims(p)}{made}')
    facts = {f["name"]: f for f in m.get("facts", [])}
    rows = ""
    for i, x in enumerate(p["parts"]):
        f = facts.get(x["name"])
        size = " x ".join(f'{f["max"][k] - f["min"][k]:,.4g}' for k in range(3)) if f else "-"
        rows += (f'<tr><td><i class="sw" style="background:{esc(x["color"])}"></i>{i + 1}</td><td>{esc(x["name"])}</td><td>{esc(x.get("function", ""))}</td>'
                 f'<td>{esc(x.get("material") or "-")}</td><td>{size}</td></tr>')
    bad = [f"{a} and {b} share {v:,.0f} mm\u00b3 of space" for a, b, v in m.get("clash", [])] + [f"{n} touches no other part: {g:g} mm from {o}" for n, o, g in m.get("loose", [])]
    bad += [f'{d["name"]} is {d["as_written"]} in the request but {d["built"]:g} mm in the model' for d in p.get("key_dims", []) if d.get("fits") is False]
    fit = (f'<div class="rev warn"><b>Model check: {len(bad)} to look at</b><ul>{"".join(f"<li>{esc(x)}</li>" for x in bad)}</ul></div>' if bad else
           '<div class="rev ok"><b>Model check: no parts overlap, every part is attached</b><small>Measured on the finished solids. Strength, heat and radiation are not checked.</small></div>')
    if m.get("holes"):
        fit += '<p class="files"><span>Holes and pockets the app cut so that parts fit: ' + esc("; ".join(f"in {a} for {b}" for a, b in m["holes"])) + ".</span></p>"
    return (f'<div class="cad" data-model="/models/{esc(m.get("key", ""))}/mesh.json"></div>'
            f'<p class="files">{link("model.step", "STEP file for CAD programs")}{link("model.stl", "STL")}{link("model.py", "CadQuery script")}</p>{fit}'
            f'<details class="sheet" open><summary>Drawing sheet</summary><div class="vis">{p.get("sheet", "")}</div></details>{_dims(p)}'
            f'<div class="parts"><b>Parts list</b><table class="t"><thead><tr><th>No.</th><th>Part</th><th>Function</th><th>Material</th><th>Size, mm</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>{made}')


def _concept(p):
    """A FLUX picture that starts from the papers. There is no exact version of it to compare with."""
    ill = p.get("illustration") or {}
    pic = ""
    if str(ill.get("data_uri", "")).startswith("data:image/"):
        what = ("redrew this figure from its description. It has not seen the original, so labels and values can be wrong."
                if p.get("redraw") else "imagined this from the passages below. It is a picture of a concept: nothing in it is measured or to scale.")
        pic = (f'<figure class="ill">{_shot(p, ill)}'
               f'<figcaption>{esc(ill.get("model", "FLUX"))} (Black Forest Labs) {what}</figcaption></figure>{_review(p, ill)}')
    parts = ""
    if p.get("parts"):
        rows = "".join(
            f'<tr><td>{i + 1}</td><td>{esc(x["name"])}</td><td>{esc(x.get("function", ""))}</td><td>{esc(x.get("material") or "-")}</td>'
            f'<td>{esc(x.get("size") or "-")}</td><td>{esc(x.get("connects_to") or "-")}</td>'
            f'<td><span class="basis {esc(x.get("basis", "assumed"))}">{"In the quotes" if x.get("basis") == "paper" else "Assumed"}</span></td></tr>'
            for i, x in enumerate(p["parts"]))
        parts = ('<div class="parts"><b>Parts list</b><table class="t"><thead><tr><th>No.</th><th>Part</th><th>Function</th><th>Material</th>'
                 f'<th>Size</th><th>Joined to</th><th>Basis</th></tr></thead><tbody>{rows}</tbody></table></div>')
    items = "".join(f"<li>{esc(x)}</li>" for x in p.get("imagined", []))
    made = f'<div class="made"><b>Assumptions, not from the papers</b><ul>{items}</ul></div>' if items else ""
    return (f'{pic}{parts}{made}<details class="scene"{"" if pic else " open"}><summary>What FLUX was asked to draw</summary>'
            f'<p>{esc(p.get("scene", ""))}</p></details>')


def render_panel(p, pid):
    t = p["type"]
    if t == "flow":
        body = f'<div class="vis">{flow.render(p, pid)}</div>'
    elif t == "venn3":
        body = f'<div class="vis">{venn.render(p, pid)}</div>'
    elif t == "bars":
        body = f'<div class="vis">{bars.render(p, pid)}</div>'
    elif t == "table":
        body = _table(p)
    elif t in ("cad", "lattice"):
        body = _model(p)
    elif t == "concept":
        body = _concept(p)
    else:
        body = _steps(p)
    ill = p.get("illustration")
    if t != "concept" and ill and str(ill.get("data_uri", "")).startswith("data:image/"):
        # FLUX is the main picture. A table stays open below it, since its cells are what people read off.
        body = (f'<figure class="ill">{_shot(p, ill)}'
                f'<figcaption>Drawn by {esc(ill.get("model", "FLUX"))} (Black Forest Labs). The picture is not proof '
                f'of what the paper says: read labels and numbers from the exact version below.</figcaption></figure>'
                f'<details class="exact"{" open" if t == "table" else ""}><summary>Exact version, drawn from the '
                f'extracted data</summary>{body}</details>{_review(p, ill)}')
    cls = "panel half" if p.get("width") == "half" else "panel"
    cap = f'<p class="cap">{esc(p["caption"])}</p>' if p.get("caption") else ""
    return (f'<section class="{cls}" id="{esc(p["id"])}"><h2>{esc(p["title"])}</h2>{cap}{body}'
            f'{_source_footer(p)}</section>')


def render_page(spec, summary=None, gen=None):
    paper = spec.get("paper", {})
    meta = [x for x in (paper.get("report_number"), paper.get("year")) if x]
    chips = "".join(f'<span class="chip">{esc(m)}</span>' for m in meta)
    for kw in paper.get("keywords", [])[:5]:
        chips += f'<span class="chip">{esc(kw)}</span>'
    facts = ""
    for f in spec.get("key_facts", []):
        pages = []
        for e in f.get("evidence", []):
            if "page" in e and e["page"] not in pages:
                pages.append(e["page"])
        pg = ", ".join(f"p.{x}" for x in pages)
        facts += (f'<div class="fact"><div class="v">{esc(f.get("value", ""))}</div>'
                  f'<div class="l">{esc(f.get("label", ""))}</div>'
                  f'<div class="n">{esc(f.get("note", ""))}{" · " + esc(pg) if pg else ""}</div></div>')
    panels = "".join(render_panel(p, f"pn{i}") for i, p in enumerate(spec["panels"]))
    g = ""
    if summary:
        ok = summary["matched"]
        tot = summary["total"]
        cls = "ok" if ok == tot and not summary["unsupported_numbers"] else "warn"
        g = (f'<div class="ground">Grounding check: <b class="{cls}">{ok} of {tot}</b> source excerpts were found in the '
             f'parsed paper' + (f'; {len(summary["unsupported_numbers"])} number(s) not found in their excerpts'
                               if summary["unsupported_numbers"] else "") + ".</div>")
    gen = gen or spec.get("generated_by", {})
    gline = " · ".join(x for x in (gen.get("provider"), gen.get("model"), gen.get("date")) if x)
    now = datetime.date.today().isoformat()
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(paper.get("title", "Visual summary"))}</title>{FAVICON}<style>{CSS}</style></head>
<body><div class="wrap">
<header class="hero"><div class="meta">Visual summary · {esc(paper.get("source", ""))}</div>
<h1>{esc(paper.get("title", ""))}</h1>
<div class="meta">{esc(", ".join(paper.get("authors", [])))}</div>
<div class="chips">{chips}</div>
<p class="summary">{esc(spec.get("summary", ""))}</p></header>
<div class="facts">{facts}</div>
{g}
<div class="notice">This page was generated by an AI system from the parsed text and figure descriptions of the paper.
Every panel lists the passages it came from. Check them against the original paper before relying on a value.</div>
<main class="grid">{panels}</main>
<footer>RADIANT-Visual · built {esc(now)}{(" · generated with " + esc(gline)) if gline else ""}</footer>
</div></body></html>"""


def render_answer_page(question, title, answer, panels_html, summary=None, gen=None):
    """A standalone page for one chat answer."""
    g = ""
    if summary:
        g = f'<div class="ground">Grounding check: <b class="{"ok" if summary["matched"] == summary["total"] else "warn"}">{summary["matched"]} of {summary["total"]}</b> source excerpts were found in the parsed papers.</div>'
    gen = gen or {}
    gline = " · ".join(x for x in (gen.get("provider"), gen.get("model")) if x)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>{FAVICON}<style>{CSS}</style></head><body><div class="wrap">
<header class="hero"><div class="meta">Question</div><h1>{esc(question)}</h1><p class="summary">{esc(answer)}</p></header>
{g}<div class="notice">Generated by an AI system from parsed paper text. Check the listed passages before relying on a value.</div>
<main class="grid">{"".join(panels_html)}</main>
<footer>RADIANT-Visual{(" · " + esc(gline)) if gline else ""} · {esc(datetime.date.today().isoformat())}</footer></div></body></html>"""
