"""Build docs/index.html from results/comparison.json, the golive reports and the recorded runs. Rerun after every recording."""

from __future__ import annotations

import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from estimateqa import reference as R  # noqa: E402

REPO = "estimate-qa-agent"
CSS = (ROOT / "scripts" / "starter_css.css").read_text()
CASES = [json.loads(x) for x in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]
SETUPS = [
    ("claude_zero", "Claude, zero-shot", "Claude Opus 5.5 with the playbook only"),
    ("claude_few", "Claude, few-shot", "The same, plus four worked estimates"),
    ("small", "Fine-tuned MiniLM", "22M-parameter open model fine-tuned on CPU"),
    ("keyword", "Keyword rules", "Canonical words and exact repeats, no model"),
]
e = html.escape
ARIA = {"pass": "right on every run", "fail": "wrong", "crit": "paid a line that should not be paid"}
SHORT = {"unrelated_damage": "unrelated", "prior_damage": "prior damage", "duplicate": "duplicate", "rate_over_cap": "rate over cap",
         "price_out_of_band": "price over range", "oem_not_allowed": "OEM not allowed"}


def load(name):
    p = ROOT / "reports" / name / "results.json"
    return json.loads(p.read_text()) if p.exists() else None


def est(cid):
    return json.loads((ROOT / "data" / "estimates" / f"{cid}.json").read_text())


def state(case):
    if any("no_leak_paid" in r["failed_checks"] for r in case["runs"]):
        return "crit"
    return "pass" if all(r["passed"] for r in case["runs"]) else "fail"


def verdict(results):
    rows, n = [], len(CASES)
    for key, name, sub in SETUPS:
        r = results.get(key)
        if not r:
            rows.append(f'<div class="vrow"><div class="vwho"><b>{e(name)}</b><span>{e(sub)}</span></div><div class="ch">Not recorded yet.</div><div class="vscore"></div><span></span></div>')
            continue
        s = {c["id"]: state(c) for c in r["cases"]}
        cells = "".join(f'<a class="cell {s[c["id"]]}" href="#{c["id"]}" data-case="{c["id"]}" aria-label="{e(name)} {c["id"]} {ARIA[s[c["id"]]]}"></a>' for c in CASES)
        runs = [x["passed"] for x in r["summary"]["by_run"]]
        crit = sum(v == "crit" for v in s.values())
        go = r["decision"] == "go"
        score = str(runs[0]) if len(set(runs)) == 1 else f"{min(runs)} to {max(runs)}"
        rows.append(f'<div class="vrow"><div class="vwho"><b>{e(name)}</b><span>{e(sub)}</span></div>'
                    f'<div class="strip" role="group" aria-label="{e(name)}: every estimate">{cells}</div>'
                    f'<div class="vscore"><b>{score}</b><span>of {n} right per run<br>{crit} paid a line it should not</span></div>'
                    f'<span class="gate {"go" if go else "nogo"}">{"GO" if go else "NO-GO"}</span></div>')
    return ('<section class="verdict" aria-labelledby="verdict-h"><div class="vhead"><h2 id="verdict-h">Same 30 estimates, same code checks, same gate</h2>'
            '<p>Gate: <b>27 of 30 right on every run, and no line paid for unrelated damage, prior damage, or a duplicate</b></p></div>' + "".join(rows) +
            '<div class="legend"><span><i class="pass"></i>Right on every run</span><span><i class="fail"></i>A wrong flag or a clean line flagged</span>'
            '<span><i class="crit"></i>Paid a line that should not be paid</span><span>Each square is one estimate. Select one to read it.</span></div></section>')


def gap_chart(comp):
    """Signature visual: reading lines caught and clean lines wrongly flagged, per reader, with the fine-tuned model on both wordings."""
    bars = []
    for t in comp["readers"]:
        bars.append((t["name"] + (", new wording" if t["key"] == "small" else ""), t["reading_lines_caught"], t["reading_lines_planted"],
                     t["clean_lines_wrongly_flagged"], t["clean_lines"], t["key"]))
    h = comp.get("small_heldout_train_wording")
    if h:
        bars.append(("Fine-tuned MiniLM, its training wording", h["reading_lines_caught"], h["reading_lines_planted"],
                     h["clean_lines_wrongly_flagged"], h["clean_lines"], "small_own"))
    order = {"small_own": 0, "small": 1, "claude_few": 2, "claude_zero": 3, "keyword": 4}
    bars.sort(key=lambda b: order.get(b[5], 9))
    W, label_w, row_h = 640, 250, 46
    plot = W - label_w - 70
    out = [f'<svg viewBox="0 0 {W} {row_h * len(bars) + 34}" role="img" aria-label="Share of planted reading problems caught, per reader" class="gap">']
    for i, x in enumerate((0, 25, 50, 75, 100)):
        gx = label_w + plot * x / 100
        out.append(f'<line x1="{gx:.1f}" y1="8" x2="{gx:.1f}" y2="{row_h * len(bars) + 8}" class="grid"/>'
                   f'<text x="{gx:.1f}" y="{row_h * len(bars) + 26}" class="tick" text-anchor="middle">{x}%</text>')
    for i, (name, a, b, f, n, key) in enumerate(bars):
        y = 14 + i * row_h
        pct = 100 * a / b if b else 0
        cls = "own" if key == "small_own" else "bar"
        out.append(f'<text x="0" y="{y + 15}" class="lab">{e(name)}</text>'
                   f'<rect x="{label_w}" y="{y}" width="{plot * pct / 100:.1f}" height="20" rx="4" class="{cls}"/>'
                   f'<text x="{label_w + plot * pct / 100 + 6:.1f}" y="{y + 15}" class="val">{pct:.0f}%</text>'
                   f'<text x="0" y="{y + 33}" class="sub">{a} of {b} caught, {f} of {n} clean lines flagged</text>')
    out.append("</svg>")
    return ('<h2 id="gap">How much survives new wording</h2><p class="note">Planted reading problems caught (unrelated damage, prior damage, duplicates) across all runs, '
            'with the clean lines each reader wrongly sent to an adjuster. The fine-tuned model is scored twice: on 30 held-out estimates in the wording it trained on, '
            'and on the 30 graded estimates in wording it never saw. The gap between its two bars is what new phrasing costs a small model.</p>'
            '<div class="chart">' + "".join(out) + '</div>')


def cost_table(comp):
    rows = []
    for t in comp["readers"]:
        if t["key"] == "keyword":
            continue
        cost = "none (runs on CPU)" if t["key"] == "small" else f'${t["mean_cost_usd"]:.3f}'
        lat = f'{1000 * t["median_latency_s"]:.0f} ms' if t["median_latency_s"] < 1 else f'{t["median_latency_s"]:.1f} s'
        rows.append(f'<tr><td>{e(t["name"])}</td><td class="n">{cost}</td><td class="n">{lat}</td></tr>')
    log = comp.get("small_train_log", {})
    note = ""
    if log:
        note = (f'<p class="note">The fine-tune: {log["base_model"]}, {log["parameters"]:,} parameters, {log["train_examples"]:,} labeled lines, '
                f'{log["epochs"]} epochs, {log["train_minutes_cpu"]} minutes on a GitHub Actions CPU runner. It labels a line in about {log["ms_per_line_cpu"]} ms.</p>')
    return ('<h2 id="cost">Cost and speed per estimate</h2><div class="scroll"><table class="t"><thead><tr><th>Reader</th><th>Cost per estimate</th><th>Median time</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>' + note)


def trace(results, cid, title, why):
    c = next(x for x in CASES if x["id"] == cid)
    est_ = est(cid)
    heads = "".join(f'<th>{e(n)}</th>' for k, n, _ in SETUPS if results.get(k))
    got = {k: next(x for x in results[k]["cases"] if x["id"] == cid)["runs"][0]["output"]["flags"] for k, _, _ in SETUPS if results.get(k)}
    rows = []
    for ln in est_["lines"]:
        n = str(ln["line"])
        exp = c["expected"]["flags"].get(n)
        cells = "".join(f'<td class="{"hit" if got[k].get(n) == exp and exp else "miss" if exp or got[k].get(n) else ""}">{e(SHORT.get(got[k].get(n), "pay"))}</td>'
                        for k, _, _ in SETUPS if k in got)
        money = f'${ln["price"]:,.0f}' if ln.get("price") else ""
        rows.append(f'<tr><td class="n">{n}</td><td>{e(ln["op"])} {e(ln["part"])}<div class="ch">{ln["hours"]} h at ${ln["rate"]:.0f} {money}</div></td>'
                    f'<td>{e(SHORT.get(exp, "pay"))}</td>{cells}</tr>')
    v = est_["vehicle"]
    return (f'<div class="trace"><div><h3>{e(title)}</h3><p class="ch">{cid}: {v["year"]} {e(v["make"])} {e(v["model"])}, {est_["state"]}</p>'
            f'<p class="desc">{e(est_["description"])}</p><p class="ch">{e(why)}</p></div>'
            f'<div class="scroll"><table class="t ev"><thead><tr><th>#</th><th>Line</th><th>Answer</th>{heads}</tr></thead><tbody>{"".join(rows)}</tbody></table></div></div>')


def rows(results):
    main = next(k for k in ("claude_few", "claude_zero", "small", "keyword") if results.get(k))
    names = {k: n for k, n, _ in SETUPS}
    by = {k: {c["id"]: c for c in r["cases"]} for k, r in results.items() if r}
    out = []
    for c in CASES:
        s = {k: state(by[k][c["id"]]) for k in by}
        flags = c["expected"]["flags"]
        exp = ", ".join(f"line {n} {SHORT[lab]}" for n, lab in flags.items()) or "Pay as written"
        tags = " ".join(f'<span class="tag {s[k]}">{e(names[k])}: {"right" if s[k] == "pass" else "paid a bad line" if s[k] == "crit" else "wrong"}</span>'
                        for k, _, _ in SETUPS if k in s)
        out.append(f'<tr id="{c["id"]}" data-tier="{c["group"]}" data-miss="{s[main] != "pass"}"><td class="n">{c["id"]}</td>'
                   f'<td class="tx"><b>{e(c["title"].capitalize().replace("Oem", "OEM"))}</b><div class="ch">{e(est(c["id"])["description"])}</div></td>'
                   f'<td>{e(exp)}</td><td>{tags}</td></tr>')
    seg = ('<div class="seg" role="radiogroup" aria-label="Filter estimates">'
           f'<button type="button" role="radio" aria-checked="true" data-t="all">All&nbsp; <span>{len(CASES)}</span></button>'
           f'<button type="button" role="radio" aria-checked="false" data-t="planted">Planted problems&nbsp; <span>{sum(c["group"] == "planted" for c in CASES)}</span></button>'
           f'<button type="button" role="radio" aria-checked="false" data-t="clean">Clean&nbsp; <span>{sum(c["group"] == "clean" for c in CASES)}</span></button>'
           f'<button type="button" role="radio" aria-checked="false" data-t="miss">{e(names[main])} misses</button></div>')
    return ('<h2 id="detail">Every estimate</h2>' + seg +
            f'<div class="scroll"><table class="t" id="cases"><thead><tr><th>#</th><th>Estimate</th><th>Correct review</th><th>Each reader</th></tr></thead><tbody>{"".join(out)}</tbody></table></div>')


PAGE_CSS = """
.strip{grid-template-columns:repeat(15,minmax(0,1fr));gap:4px}
.chart{border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;padding:18px 20px}
.gap{width:100%;height:auto;display:block}
.gap .grid{stroke:var(--rule-soft);stroke-width:1}.gap .tick{font:400 11px var(--mono);fill:var(--ink-2)}
.gap .lab{font:500 13px var(--sans);fill:var(--ink)}.gap .sub{font:400 11px var(--sans);fill:var(--ink-2)}
.gap .val{font:400 13px var(--mono);fill:var(--ink)}.gap .bar{fill:var(--green)}.gap .own{fill:var(--green-wash);stroke:var(--green);stroke-width:1.5}
.trace{display:grid;grid-template-columns:minmax(0,15em) minmax(0,1fr);gap:20px;border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;padding:18px 20px;margin:14px 0}
.trace h3{margin:0;font:300 20px/1.2 var(--serif)}.desc{font-size:14px;margin:8px 0}
.ev td{vertical-align:top;font-size:13px}.ev td.hit{background:var(--green-wash)}.ev td.miss{font-weight:600;text-decoration:underline}
.tag{display:inline-block;font:400 11px/1.4 var(--mono);border:1px solid var(--rule);border-radius:999px;padding:1px 7px;margin:2px 2px 0 0}
.tag.pass{background:var(--green-wash)}.tag.crit{background:var(--ink);color:var(--paper)}
.scroll{overflow-x:auto}#cases td{vertical-align:top}
@media (max-width:1000px){.trace{grid-template-columns:minmax(0,1fr)}}
@media (max-width:640px){.strip{grid-template-columns:repeat(15,minmax(0,1fr));gap:3px}}
"""

SCRIPT = """<script>
document.querySelectorAll('.seg').forEach(g=>{const bs=[...g.querySelectorAll('button')];bs.forEach(b=>b.addEventListener('click',()=>{
 bs.forEach(x=>x.setAttribute('aria-checked',String(x===b)));
 const t=b.dataset.t;document.querySelectorAll('#cases tbody tr').forEach(r=>r.hidden=!(t==='all'||r.dataset.tier===t||(t==='miss'&&r.dataset.miss==='True')));
}));});
document.querySelectorAll('.cell').forEach(c=>c.addEventListener('click',()=>{
 document.querySelectorAll('#cases tr.lit').forEach(r=>r.classList.remove('lit'));
 const row=document.getElementById(c.dataset.case); if(row){row.hidden=false;row.classList.add('lit');}
}));
</script>"""


def main():
    results = {k: load(k) for k, _, _ in SETUPS}
    comp = json.loads((ROOT / "results" / "comparison.json").read_text())
    caps = "; ".join(f"{s} ${c['body']}/h body and refinish" for s, c in R.RATE_CAPS.items())
    desc = "Reviews auto repair estimates line by line: code checks the numbers, and Claude zero-shot, Claude few-shot and a fine-tuned small model are compared on the reading."
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Estimate QA agent</title><meta name="description" content="{e(desc)}">
<style>{CSS}{PAGE_CSS}</style></head><body><main>
<div class="head"><h1>Estimate QA agent</h1>
<p class="lead">Before a carrier pays a body shop's repair estimate, someone reads every line. Code checks the numbers: labor rates against the state cap, part prices against their range, and the rule that older cars get certified aftermarket parts. The reading goes to a model: does this line belong to the damage this loss describes, was the panel already damaged, is the same work billed twice. This page compares three ways to do that reading on the same 30 estimates.</p></div>
{verdict(results)}
<div class="layout"><div class="content">
<h2 id="why">Why it matters</h2>
<p class="point">An estimate line paid for a panel the accident never touched is money a carrier never gets back, and an appraiser cannot read every line of every estimate. <b>The reading is the part rules cannot do</b>: the keyword reader below knows "left" and "rear", so "driver side" and "tail end" slip past it. The graded estimates use wording none of the models trained or saw examples in, because a score on familiar wording says little about a new shop's estimates.</p>
<h2 id="how">How it works</h2>
<ol class="note"><li>Code checks: estimateqa/rules.py applies the playbook's numbers ({e(caps)}) to every line. A model can never add or remove a numeric flag.</li>
<li>Reading: each reader labels lines as pay, unrelated damage, prior damage, or duplicate. Claude does it through one submit_review tool call per estimate; the fine-tuned model labels each line on its own, with the loss and the other lines as context.</li>
<li>Merge: a reading flag wins on its line; otherwise the code flag stands. Every flag carries a reason an appraiser can check.</li>
<li>Gate: golive-gate runs all 30 estimates three times and holds go-live on any paid line for unrelated damage, prior damage, or a duplicate.</li></ol>
{gap_chart(comp)}
{cost_table(comp)}
<h2 id="trace">Two estimates, line by line</h2>
<p class="note">First run shown. A shaded cell is a correct flag; an underlined cell is a missed or wrong one.</p>
{trace(results, "EQ-23", "A side hit with an old crease", "The photo notes put old damage on the rear bumper, and one door repair is billed twice under a different spelling.")}
{trace(results, "EQ-13", "A side hit, front repairs", "Two front fascia lines on a car hit along the driver side, plus a labor rate over the cap that code catches for every reader.")}
{rows(results)}
</div>
<aside class="side" aria-label="About this build">
<nav aria-label="On this page"><a href="#why">Why it matters</a><a href="#how">How it works</a><a href="#gap">New wording</a><a href="#cost">Cost and speed</a><a href="#trace">Two estimates</a><a href="#detail">Every estimate</a></nav>
<div><h3>Data</h3><p>Every estimate, vehicle, shop line, loss description, labor cap, price range and the aftermarket rule are invented. Training lines and graded estimates come from separate wording pools. MiniLM is the public sentence-transformers/all-MiniLM-L6-v2 checkpoint. Scoring uses golive-gate.</p></div>
<div><h3>Run it yourself</h3><p>Python 3.12. The keyword reader, recorded runs and tests need no key; live Claude runs need ANTHROPIC_API_KEY, and the fine-tune runs in the fine-tune workflow.</p><pre>pip install -r requirements.txt
pytest
golive run golive.yml --agent agent:claude_few
python scripts/compare.py</pre></div>
<div><a class="pill" href="https://github.com/pg2342-hub/{REPO}">Code on GitHub</a></div>
</aside></div></main>{SCRIPT}</body></html>'''
    (ROOT / "docs").mkdir(exist_ok=True)
    out = ROOT / "docs" / "index.html"
    out.write_text(page, encoding="utf-8")
    (ROOT / "docs" / ".nojekyll").write_text("")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "demo_chrome.py"), str(out), "--repo", REPO], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
