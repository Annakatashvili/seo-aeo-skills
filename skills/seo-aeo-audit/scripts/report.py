#!/usr/bin/env python3
"""Score an audit and render the HTML report and the hand-off list.

The agent writes the judgement (findings.json); this script does the arithmetic and
the layout, so grades always match the formula and every report looks the same.

    python3 report.py findings.json --out report.html [--handoff handoff.md] [--checks ../references/checks.json]
    python3 report.py findings.json --validate-only

findings.json schema: see references/findings-schema.md. Standard library only.
"""
import argparse
import html
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CHECKS = os.path.join(HERE, "..", "references", "checks.json")
RESULTS = {"pass", "partial", "fail", "na", "unconfirmed"}
OWNERS = {"developer": "Developer", "site-owner": "Site owner", "decision": "Decision needed"}
SEVERITIES = ["critical", "important", "polish"]
STATUSES = {"new", "still-open", "regressed", "fixed"}


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def grade(pct, bands):
    for floor, letter in bands:
        if pct >= floor:
            band_top = next((f for f, _ in bands if f > floor), 100)
            if pct >= band_top - 3 and letter not in ("A", "F"):
                return letter + "+"
            if pct < floor + 3 and letter != "F":
                return letter + "−"
            return letter
    return "F"


def score(audit, catalog):
    pts, fac = catalog["severity_points"], catalog["result_factor"]
    results = {c["id"]: c for c in audit.get("checks", [])}
    themes = {}
    totals = {"earned": 0.0, "possible": 0, "applicable": 0}
    rows = []
    for chk in catalog["checks"]:
        r = results.get(chk["id"], {"result": "unconfirmed", "note": "not assessed"})
        res = r.get("result", "unconfirmed")
        t = themes.setdefault(chk["theme"], {"earned": 0.0, "possible": 0, "applicable": 0})
        p = pts[chk["severity"]]
        if res != "na":
            t["applicable"] += p
            totals["applicable"] += p
        if res in fac:
            t["earned"] += p * fac[res]
            t["possible"] += p
            totals["earned"] += p * fac[res]
            totals["possible"] += p
        rows.append({**chk, "result": res, "note": r.get("note", "")})
    out = {"themes": {}, "rows": rows}
    for key, t in themes.items():
        if t["possible"]:
            pct = round(100 * t["earned"] / t["possible"])
            out["themes"][key] = {"pct": pct, "grade": grade(pct, catalog["grade_bands"]),
                                  "coverage": round(100 * t["possible"] / t["applicable"]) if t["applicable"] else 0}
        else:
            out["themes"][key] = {"pct": None, "grade": "n/a", "coverage": 0}
    pct = round(100 * totals["earned"] / totals["possible"]) if totals["possible"] else 0
    out["overall"] = {"pct": pct, "grade": grade(pct, catalog["grade_bands"]),
                      "coverage": round(100 * totals["possible"] / totals["applicable"]) if totals["applicable"] else 0}
    return out


def validate(audit, catalog):
    problems = []
    ids = {c["id"] for c in catalog["checks"]}
    seen = set()
    for c in audit.get("checks", []):
        if c.get("id") not in ids:
            problems.append(f"unknown check id {c.get('id')}")
        if c.get("result") not in RESULTS:
            problems.append(f"{c.get('id')}: result must be one of {sorted(RESULTS)}")
        if c.get("result") in ("na", "unconfirmed") and not c.get("note"):
            problems.append(f"{c.get('id')}: {c.get('result')} needs a note saying why")
        seen.add(c.get("id"))
    for missing in sorted(ids - seen):
        problems.append(f"{missing}: no result (every check needs pass/partial/fail/na/unconfirmed)")
    failing = {c["id"] for c in audit.get("checks", []) if c.get("result") in ("fail", "partial")}
    covered = set()
    for i, f in enumerate(audit.get("findings", []), 1):
        tag = f"finding {i} ({f.get('title', 'untitled')[:40]})"
        for field in ("title", "checks", "severity", "evidence", "why", "owner", "effort"):
            if not f.get(field):
                problems.append(f"{tag}: missing '{field}'")
        if f.get("severity") not in SEVERITIES:
            problems.append(f"{tag}: severity must be one of {SEVERITIES}")
        if f.get("owner") not in OWNERS:
            problems.append(f"{tag}: owner must be one of {sorted(OWNERS)}")
        if f.get("owner") == "developer" and not (f.get("fix_prompt") or f.get("steps")):
            problems.append(f"{tag}: developer findings need a fix_prompt or steps")
        if f.get("owner") in ("site-owner", "decision") and not f.get("steps"):
            problems.append(f"{tag}: {f.get('owner')} findings need numbered steps")
        if f.get("status") and f["status"] not in STATUSES:
            problems.append(f"{tag}: status must be one of {sorted(STATUSES)}")
        covered.update(f.get("checks", []))
        blob = json.dumps(f)
        if "{{" in blob or "[placeholder]" in blob.lower() or "TODO" in blob:
            problems.append(f"{tag}: contains a placeholder")
    for cid in sorted(failing - covered):
        problems.append(f"{cid}: failed or partial but no finding covers it")
    for key in ("site", "date"):
        if not audit.get(key):
            problems.append(f"missing top-level '{key}'")
    return problems


# ------------------------------------------------------------------ rendering

CSS = """
:root{--bg:#fbfaf7;--fg:#1d1d1b;--muted:#5f5e5a;--line:#e4e1da;--card:#fff;--accent:#1f5f8b;
--crit:#b3261e;--imp:#9a5b00;--pol:#4a5a6a;--ok:#1e6b3a;--chip:#f0ede6}
@media (prefers-color-scheme:dark){:root{--bg:#141413;--fg:#ecebe6;--muted:#a8a69f;--line:#2e2d2a;--card:#1c1c1a;
--accent:#7fb3d9;--crit:#f2867e;--imp:#e7b66a;--pol:#a9b6c3;--ok:#7fcf98;--chip:#262523}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:920px;margin:0 auto;padding:32px 20px 64px}h1{font-size:28px;line-height:1.2;margin:0 0 6px}
h2{font-size:20px;margin:40px 0 12px;padding-top:12px;border-top:1px solid var(--line)}h3{font-size:16px;margin:0 0 6px}
.meta{color:var(--muted);font-size:14px}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:16px 0}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px}
.big{font-size:34px;font-weight:700;line-height:1}.small{font-size:13px;color:var(--muted)}
.finding{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--pol);border-radius:8px;padding:16px;margin:12px 0}
.finding.critical{border-left-color:var(--crit)}.finding.important{border-left-color:var(--imp)}
.chip{display:inline-block;background:var(--chip);border-radius:99px;padding:1px 9px;font-size:12px;margin:0 4px 4px 0;color:var(--muted)}
.chip.critical{color:var(--crit)}.chip.important{color:var(--imp)}.chip.pass{color:var(--ok)}.chip.fail{color:var(--crit)}.chip.partial{color:var(--imp)}
details{margin-top:8px}summary{cursor:pointer;color:var(--accent);font-size:14px}
pre{white-space:pre-wrap;background:var(--chip);padding:12px;border-radius:6px;font-size:13px;overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px}td,th{text-align:left;padding:7px 6px;border-bottom:1px solid var(--line);vertical-align:top}
.cols{display:grid;grid-template-columns:1fr 1fr;gap:16px}@media (max-width:700px){.cols{grid-template-columns:1fr}}
ul,ol{padding-left:20px}a{color:var(--accent)}.note{background:var(--chip);border-radius:8px;padding:12px 14px;margin:12px 0}
@media print{body{background:#fff;color:#000}.finding,.card{break-inside:avoid}details{display:block}details>*{display:block}}
"""


def e(x):
    return html.escape(str(x or ""))


def li(items):
    return "".join(f"<li>{e(i)}</li>" for i in items)


def render(audit, catalog, s):
    th = catalog["themes"]
    brand = audit.get("prepared_by", "")
    o = s["overall"]
    out = [f"<!DOCTYPE html><html lang='{e(audit.get('language', 'en'))}'><head><meta charset='utf-8'>",
           "<meta name='viewport' content='width=device-width,initial-scale=1'>",
           f"<title>SEO and AEO audit: {e(audit['site'])} ({e(audit['date'])})</title><style>{CSS}</style></head><body><main>"]
    kind = "Follow-up audit" if audit.get("mode") == "reaudit" else "Technical SEO and AEO audit"
    out.append(f"<p class='meta'>{e(kind)}</p><h1>{e(audit['site'])}</h1>")
    out.append(f"<p class='meta'>{e(audit['date'])}" + (f" · Prepared by {e(brand)}" if brand else "") +
               (f" · Platform: {e(audit['platform'])}" if audit.get("platform") else "") + "</p>")
    if audit.get("summary"):
        out.append(f"<p>{e(audit['summary'])}</p>")
    if audit.get("before_you_start"):
        out.append(f"<div class='note'><strong>Before you start:</strong> {e(audit['before_you_start'])}</div>")

    prev = audit.get("previous") or {}
    out.append("<div class='grid'>")
    pv = f"<div class='small'>was {e(prev.get('overall'))}%</div>" if prev.get("overall") is not None else ""
    out.append(f"<div class='card'><div class='small'>Overall</div><div class='big'>{e(o['grade'])}</div><div class='small'>{o['pct']}% · {o['coverage']}% verified</div>{pv}</div>")
    for key, name in th.items():
        t = s["themes"].get(key)
        if not t or t["grade"] == "n/a":
            continue
        was = (prev.get("themes") or {}).get(key)
        wtxt = f"<div class='small'>was {e(was)}%</div>" if was is not None else ""
        out.append(f"<div class='card'><div class='small'>{e(name)}</div><div class='big'>{e(t['grade'])}</div><div class='small'>{t['pct']}% · {t['coverage']}% verified</div>{wtxt}</div>")
    out.append("</div>")
    out.append("<p class='small'>Grades cover verified checks only. “Verified” is the share of applicable checks that could be tested this run; the rest are listed under “Not scored”. Grades show where the biggest gains are. They are not a ranking forecast.</p>")

    findings = audit.get("findings", [])
    open_f = [f for f in findings if f.get("status") != "fixed"]
    fixed = [f for f in findings if f.get("status") == "fixed"]
    out.append("<h2>Findings</h2>")
    if not open_f:
        out.append("<p>No open findings.</p>")
    for sev in SEVERITIES:
        group = [f for f in open_f if f.get("severity") == sev]
        if not group:
            continue
        out.append(f"<h3 style='margin-top:20px'>{sev.title()} ({len(group)})</h3>")
        for f in group:
            chips = "".join(f"<span class='chip'>{e(c)}</span>" for c in f.get("checks", []))
            chips += f"<span class='chip {e(sev)}'>{e(sev)}</span><span class='chip'>{e(OWNERS.get(f.get('owner'), ''))}</span><span class='chip'>Effort {e(f.get('effort'))}</span>"
            if f.get("status") and f["status"] != "new":
                chips += f"<span class='chip'>{e(f['status'])}</span>"
            out.append(f"<div class='finding {e(sev)}'><h3>{e(f['title'])}</h3>{chips}")
            out.append(f"<p><strong>Why it matters:</strong> {e(f.get('why'))}</p>")
            ev = f.get("evidence")
            out.append("<p><strong>Evidence:</strong></p><ul>" + li(ev if isinstance(ev, list) else [ev]) + "</ul>")
            if f.get("where"):
                out.append(f"<p class='small'><strong>Where to fix:</strong> {e(f['where'])}</p>")
            if f.get("steps"):
                out.append("<details open><summary>Steps</summary><ol>" + li(f["steps"]) + "</ol></details>")
            if f.get("fix_prompt"):
                out.append(f"<details><summary>Prompt for an AI coding agent</summary><pre>{e(f['fix_prompt'])}</pre></details>")
            if f.get("verify"):
                out.append(f"<p class='small'><strong>Done when:</strong> {e(f['verify'])}</p>")
            out.append("</div>")

    if fixed:
        out.append("<h2>Verified fixed</h2><ul>" + "".join(f"<li>{e(f['title'])} <span class='small'>({e(', '.join(f.get('checks', [])))}) {e(f.get('verify', ''))}</span></li>" for f in fixed) + "</ul>")

    dev = [f for f in open_f if f.get("owner") == "developer"]
    you = [f for f in open_f if f.get("owner") in ("site-owner", "decision")]
    order = lambda f: (SEVERITIES.index(f.get("severity", "polish")), "SML".find(str(f.get("effort", "M"))[:1]))  # noqa: E731
    out.append("<h2>Action plan</h2><div class='cols'>")
    out.append("<div class='card'><h3>Developer or AI coding agent</h3><ol>" + "".join(f"<li>{e(f['title'])} <span class='small'>· {e(f.get('severity'))} · {e(f.get('effort'))}</span></li>" for f in sorted(dev, key=order)) + "</ol></div>")
    out.append("<div class='card'><h3>Site owner (logins and decisions)</h3><ol>" + "".join(f"<li>{e(f['title'])} <span class='small'>· {e(f.get('severity'))} · {e(f.get('effort'))}</span></li>" for f in sorted(you, key=order)) + "</ol></div></div>")

    if audit.get("strengths"):
        out.append("<h2>Working well: keep it</h2><ul>" + li(audit["strengths"]) + "</ul>")
    if audit.get("page_rules"):
        out.append("<h2>Rules for every new page</h2><ul>" + li(audit["page_rules"]) + "</ul>")

    exp = audit.get("experimental", [])
    if exp:
        cat = {x["id"]: x for x in catalog.get("experimental", [])}
        out.append("<h2>Experimental signals (reported, not scored)</h2><p class='small'>These may help with AI answer engines, but there is no confirmed evidence yet. They do not affect the grade.</p><table><tr><th>Item</th><th>Status</th><th>Note</th></tr>")
        for x in exp:
            base = cat.get(x.get("id"), {})
            out.append(f"<tr><td>{e(x.get('name') or base.get('name'))}</td><td>{e(x.get('status'))}</td><td>{e(x.get('note') or base.get('note'))}</td></tr>")
        out.append("</table>")

    out.append("<h2>All checks</h2><table><tr><th>ID</th><th>Check</th><th>Result</th><th>Note</th></tr>")
    for r in s["rows"]:
        out.append(f"<tr><td>{e(r['id'])}</td><td>{e(r['name'])} <span class='small'>· {e(r['severity'])}, {e(r['evidence'])}</span></td><td><span class='chip {e(r['result'])}'>{e(r['result'])}</span></td><td class='small'>{e(r['note'])}</td></tr>")
    out.append("</table>")
    ns = [r for r in s["rows"] if r["result"] in ("na", "unconfirmed")]
    if ns:
        out.append("<h2>Not scored this run</h2><ul>" + "".join(f"<li><strong>{e(r['id'])}</strong> {e(r['name'])}: {e(r['result'])}. {e(r['note'])}</li>" for r in ns) + "</ul>")
    if audit.get("limits"):
        out.append("<h2>Method and limits</h2><ul>" + li(audit["limits"]) + "</ul>")
    if audit.get("next_audit"):
        out.append(f"<p class='note'><strong>Next audit:</strong> {e(audit['next_audit'])}. Search engines need days to weeks to recrawl; judge results on the follow-up, not the day after the fix.</p>")
    out.append("</main></body></html>")
    return "\n".join(out)


def handoff(audit, s):
    lines = [f"# Fix list: {audit['site']} ({audit['date']})", "",
             f"Overall {s['overall']['grade']} ({s['overall']['pct']}%, {s['overall']['coverage']}% verified).", ""]
    for owner, label in OWNERS.items():
        items = [f for f in audit.get("findings", []) if f.get("owner") == owner and f.get("status") != "fixed"]
        if not items:
            continue
        lines += [f"## {label}", ""]
        for f in sorted(items, key=lambda f: SEVERITIES.index(f.get("severity", "polish"))):
            lines.append(f"### [{f.get('severity')}] {f['title']} ({', '.join(f.get('checks', []))}, effort {f.get('effort')})")
            lines.append("")
            lines.append(f"Why: {f.get('why')}")
            if f.get("where"):
                lines.append(f"Where: {f['where']}")
            if f.get("steps"):
                lines += [""] + [f"{i}. {st}" for i, st in enumerate(f["steps"], 1)]
            if f.get("fix_prompt"):
                lines += ["", "```", f["fix_prompt"], "```"]
            if f.get("verify"):
                lines += ["", f"Done when: {f['verify']}"]
            lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("findings")
    ap.add_argument("--checks", default=DEFAULT_CHECKS)
    ap.add_argument("--out", default="report.html")
    ap.add_argument("--handoff", help="also write a Markdown fix list for developers and the site owner")
    ap.add_argument("--validate-only", action="store_true")
    ap.add_argument("--strict", action="store_true", help="exit non-zero if validation finds problems")
    args = ap.parse_args()
    audit, catalog = load(args.findings), load(args.checks)
    problems = validate(audit, catalog)
    for p in problems:
        print("VALIDATION:", p, file=sys.stderr)
    s = score(audit, catalog)
    print(json.dumps({"overall": s["overall"], "themes": s["themes"]}, indent=2))
    if args.validate_only:
        sys.exit(1 if problems else 0)
    if problems and args.strict:
        sys.exit(1)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(render(audit, catalog, s))
    print(f"Wrote {args.out}", file=sys.stderr)
    if args.handoff:
        with open(args.handoff, "w", encoding="utf-8") as f:
            f.write(handoff(audit, s))
        print(f"Wrote {args.handoff}", file=sys.stderr)


if __name__ == "__main__":
    main()
