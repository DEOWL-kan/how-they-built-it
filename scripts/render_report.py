#!/usr/bin/env python3
"""Render validated report.json into decision-first Markdown & single-file HTML,
or build an unlimited N-competitor / self-audit comparison matrix.

Eliminates double-entry drift between validated report.json and human deliverables:
  render_report.py report.json --out /tmp/delivery
  render_report.py report.json --stdout
  render_report.py --compare a.json b.json c.json d.json --self ours.json --out /tmp/matrix

stdlib-only (Python 3.8+). Refuses writing deliverables inside this repository.
"""
import argparse
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_report  # noqa: E402

REPO = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CSS = """
body{font:15px/1.6 system-ui,-apple-system,sans-serif;max-width:1120px;margin:0 auto;padding:24px 18px;background:#fff;color:#18181b}
h1{font-size:1.5em;margin:0 0 6px} h2{font-size:1.15em;margin:26px 0 10px;border-bottom:1px solid #e4e4e7;padding-bottom:4px}
.meta{color:#71717a;font-size:.9em;margin:0 0 16px}
table{width:100%;border-collapse:collapse;margin:10px 0 18px;font-size:.93em}
th,td{border:1px solid #e4e4e7;padding:8px 10px;text-align:left;vertical-align:top}
th{background:#f4f4f5;font-weight:600}
.self-col{background:#eff6ff}
.badge{display:inline-block;font-size:.76em;font-weight:700;padding:1px 6px;border-radius:4px;letter-spacing:.02em}
.pass{background:#dcfce7;color:#166534} .plausible{background:#fef3c7;color:#92400e} .skip{background:#f3f4f6;color:#4b5563}
.proposal{background:#dbeafe;color:#1e40af}
.card{border:1px solid #e4e4e7;border-radius:8px;padding:12px 14px;margin:10px 0;background:#fafafa}
details{border:1px solid #e4e4e7;border-radius:8px;padding:10px 14px;margin:12px 0}
summary{cursor:pointer;font-weight:600}
code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.88em}
a{color:#2563eb;text-decoration:none} a:hover{text-decoration:underline}
@media (prefers-color-scheme:dark){body{background:#111214;color:#e4e4e7}h2,table,th,td,details,.card{border-color:#2e3035}th,.card{background:#1a1c20}.self-col{background:#1d2536}.meta{color:#a1a1aa}a{color:#60a5fa}}
""".strip()


def load_validated(path):
    with open(path, encoding="utf-8") as f:
        report = json.load(f, object_pairs_hook=check_report.unique_object,
                           parse_constant=check_report.reject_constant)
    errors = check_report.validate(report)
    if errors:
        raise ValueError(f"{path} failed validation:\n" + "\n".join(errors))
    return report


def _badge(status, basis=""):
    cls = "proposal" if basis == "proposal" else status.lower()
    label = f"{status} (proposal)" if basis == "proposal" and status.upper() != "PROPOSAL" else status
    return f'<span class="badge {cls}">{html.escape(label)}</span>'


def _escape_md(text):
    return str(text).replace("|", "\\|").replace("\n", " ")


def render_single(report, walkthrough_md=None):
    ctx = report["context"]
    questions = {q["id"]: q for q in report["questions"]}
    claims = report["claims"]
    evidence = report["evidence"]
    coverage = report["coverage"]
    title = f"{ctx['product']} ({ctx['platform']} {ctx['version']}) — Research Summary"

    # Markdown (decision-first: conclusions & proposals on top, evidence & coverage at bottom)
    md = [
        f"# {title}",
        "",
        f"- **Goal**: {ctx['goal']}",
        f"- **Observed**: `{ctx['observed_at']}` · **Depth**: target `{ctx['target_depth']}` → achieved `{ctx['achieved_depth']}`",
    ]
    if ctx.get("gaps"):
        md.append(f"- **Depth gaps**: {'; '.join(ctx['gaps'])}")
    md += ["", "## Key Conclusions & Proposals", "",
           "| Question | Conclusion | Scope / Basis | Status | Evidence |",
           "|---|---|---|---|---|"]
    for c in claims:
        q = questions.get(c["question_id"], {})
        ev_refs = ", ".join(f"`{i}`" for i in c["evidence_ids"]) or "—"
        md.append(f"| {_escape_md(q.get('text', c['question_id']))} | {_escape_md(c['text'])} "
                  f"| `{c['scope']}` / `{c['basis']}` | **{c['status']}** | {ev_refs} |")

    proposals = [c for c in claims if c["basis"] == "proposal" or c["scope"] == "design"]
    if proposals:
        md += ["", "## Actionable Recommendations", ""]
        for p in proposals:
            md.append(f"- **{p['text']}** — {p['rationale']}")

    if walkthrough_md:
        md += ["", walkthrough_md.strip()]

    md += ["", "## Coverage", "", "| Target | Status | Notes |", "|---|---|---|"]
    for row in coverage:
        md.append(f"| {_escape_md(row['target'])} | `{row['status']}` | {_escape_md(row['reason'])} |")

    md += ["", "## Evidence Index", ""]
    for e in evidence:
        loc = e["locator"]
        md.append(f"- **`{e['id']}`** `[{e['source']}]` ({e['kind']}) — {e['observation']} "
                  f"(`{loc['target']}` @ `{loc['position']}`)")
        if e.get("limitations"):
            md.append(f"  - Limits: {'; '.join(e['limitations'])}")

    # HTML (single-file offline dashboard, evidence collapsed by default)
    eh = html.escape
    claim_rows = []
    for c in claims:
        q = questions.get(c["question_id"], {})
        refs = " ".join(f'<a href="#ev-{eh(i)}"><code>{eh(i)}</code></a>' for i in c["evidence_ids"]) or "—"
        alts = f'<div class="meta">Alternatives: {eh("; ".join(c["alternatives"]))}</div>' if c.get("alternatives") else ""
        claim_rows.append(
            f"<tr><td>{eh(q.get('text', c['question_id']))}</td>"
            f"<td><strong>{eh(c['text'])}</strong><div class='meta'>{eh(c['rationale'])}</div>{alts}</td>"
            f"<td><code>{eh(c['scope'])}</code> / <code>{eh(c['basis'])}</code></td>"
            f"<td>{_badge(c['status'], c['basis'])}</td><td>{refs}</td></tr>"
        )
    cov_rows = "".join(
        f"<tr><td>{eh(r['target'])}</td><td><code>{eh(r['status'])}</code></td><td>{eh(r['reason'])}</td></tr>"
        for r in coverage
    )
    ev_items = []
    for e in evidence:
        loc = e["locator"]
        lim = f" · <em>Limits: {eh('; '.join(e['limitations']))}</em>" if e.get("limitations") else ""
        ev_items.append(
            f'<li id="ev-{eh(e["id"])}"><code>{eh(e["id"])}</code> <strong>[{eh(e["source"])}]</strong> '
            f'({eh(e["kind"])}): {eh(e["observation"])} — <code>{eh(loc["target"])}</code> @ <code>{eh(loc["position"])}</code>{lim}</li>'
        )
    gaps_html = f"<div class='card'><strong>Depth gaps:</strong> {eh('; '.join(ctx['gaps']))}</div>" if ctx.get("gaps") else ""
    page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{eh(title)}</title><style>{CSS}</style>
<h1>{eh(title)}</h1>
<p class="meta">Goal: {eh(ctx['goal'])} · Observed: {eh(ctx['observed_at'])} · Depth: {eh(ctx['target_depth'])} → {eh(ctx['achieved_depth'])}</p>
{gaps_html}
<h2>Key Conclusions &amp; Proposals</h2>
<table><thead><tr><th>Question</th><th>Conclusion</th><th>Scope / Basis</th><th>Status</th><th>Evidence</th></tr></thead>
<tbody>{"".join(claim_rows)}</tbody></table>
<details open><summary>Coverage ({len(coverage)})</summary>
<table><thead><tr><th>Target</th><th>Status</th><th>Reason</th></tr></thead><tbody>{cov_rows}</tbody></table>
</details>
<details><summary>Evidence Index ({len(evidence)} items)</summary><ol>{"".join(ev_items)}</ol></details>
"""
    return "\n".join(md) + "\n", page


def render_comparison(reports, self_report=None, title="Cross-Product Decision Matrix"):
    """Align any number of validated reports (plus optional self-audit report) by question ID."""
    ordered = ([("SELF", self_report)] if self_report else []) + [(f"P{i}", r) for i, r in enumerate(reports, 1)]
    if not ordered:
        raise ValueError("need at least one report to compare")

    # Preserve first-seen order of questions across all reports (keyed by question.id)
    q_order = []
    q_text = {}
    for _, rep in ordered:
        for q in rep["questions"]:
            qid = q["id"]
            if qid not in q_text:
                q_order.append(qid)
                q_text[qid] = q["text"]

    # Map (tag, qid) -> list of non-proposal claims; collect design proposals separately
    cells = {}
    proposals = {qid: [] for qid in q_order}
    for tag, rep in ordered:
        for c in rep["claims"]:
            qid = c["question_id"]
            if qid not in q_text:
                q_order.append(qid)
                q_text[qid] = qid
                proposals[qid] = []
            if c["basis"] == "proposal" or c["scope"] == "design":
                proposals[qid].append(f"{c['text']}")
            else:
                cells.setdefault((tag, qid), []).append(c)

    headers = [f"{'[OUR PRODUCT] ' if tag == 'SELF' else ''}{r['context']['product']} ({r['context']['platform']})"
               for tag, r in ordered]
    has_proposals = any(proposals.values())

    # Markdown
    md = [f"# {title}", "", f"Compared **{len(ordered)}** product(s) (no arbitrary cap — aligned by decision question).", ""]
    md.append("| Product | Platform / Version | Depth (Target → Achieved) | Key Gaps |")
    md.append("|---|---|---|---|")
    for tag, r in ordered:
        c = r["context"]
        prefix = "**[SELF]** " if tag == "SELF" else ""
        md.append(f"| {prefix}{_escape_md(c['product'])} | {_escape_md(c['platform'])} / `{c['version']}` "
                  f"| `{c['target_depth']}` → `{c['achieved_depth']}` | {_escape_md('; '.join(c.get('gaps') or []) or '—')} |")

    col_names = ["Decision Question"] + headers + (["Our Recommendation"] if has_proposals else [])
    md += ["", "## Comparison Matrix", "",
           "| " + " | ".join(_escape_md(h) for h in col_names) + " |",
           "|" + "|".join(["---"] * len(col_names)) + "|"]

    html_rows = []
    eh = html.escape
    for qid in q_order:
        md_row = [_escape_md(q_text[qid])]
        h_cells = [f"<td><strong>{eh(q_text[qid])}</strong><div class='meta'><code>{eh(qid)}</code></div></td>"]
        for tag, _ in ordered:
            cls = ' class="self-col"' if tag == "SELF" else ""
            cs = cells.get((tag, qid), [])
            if not cs:
                md_row.append("`SKIP` (not covered)")
                h_cells.append(f"<td{cls}>{_badge('SKIP')} <span class='meta'>not covered</span></td>")
            else:
                parts_md, parts_h = [], []
                for c in cs:
                    evs = ",".join(f"{tag.lower()}:{i}" for i in c["evidence_ids"])
                    parts_md.append(f"{_escape_md(c['text'])} (**{c['status']}**" + (f" `{evs}`" if evs else "") + ")")
                    parts_h.append(f"<div>{_badge(c['status'])} {eh(c['text'])}"
                                   + (f" <code>{eh(evs)}</code>" if evs else "") + "</div>")
                md_row.append("<br>".join(parts_md))
                h_cells.append(f"<td{cls}>{''.join(parts_h)}</td>")
        if has_proposals:
            recs = list(dict.fromkeys(proposals.get(qid, [])))
            md_row.append(_escape_md("; ".join(recs)) if recs else "—")
            prop_badge = _badge("PROPOSAL", "proposal")
            rec_html = "".join(f"<div>{prop_badge} {eh(x)}</div>" for x in recs) or "—"
            h_cells.append(f"<td>{rec_html}</td>")
        md.append("| " + " | ".join(md_row) + " |")
        html_rows.append("<tr>" + "".join(h_cells) + "</tr>")

    th_cells = ["<th>Decision Question</th>"]
    for (tag, _), h in zip(ordered, headers):
        cls = ' class="self-col"' if tag == "SELF" else ""
        th_cells.append(f"<th{cls}>{eh(h)}</th>")
    if has_proposals:
        th_cells.append("<th>Our Recommendation</th>")
    th_html = "".join(th_cells)

    ev_blocks = []
    for tag, rep in ordered:
        c = rep["context"]
        items = "".join(
            f"<li><code>{eh(tag.lower())}:{eh(e['id'])}</code> <strong>[{eh(e['source'])}]</strong> "
            f"{eh(e['observation'])} — <code>{eh(e['locator']['target'])}</code> @ <code>{eh(e['locator']['position'])}</code></li>"
            for e in rep["evidence"]
        )
        ev_blocks.append(f"<details><summary>{eh(c['product'])} ({eh(c['platform'])} {eh(c['version'])}) — {len(rep['evidence'])} evidence items</summary><ol>{items}</ol></details>")

    page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{eh(title)}</title><style>{CSS}</style>
<h1>{eh(title)}</h1>
<p class="meta">Aligned across {len(ordered)} product(s) by decision question. Each cell links back to its source evidence.</p>
<table><thead><tr>{th_html}</tr></thead><tbody>{"".join(html_rows)}</tbody></table>
<h2>Source Evidence by Product</h2>
{"".join(ev_blocks)}
"""
    return "\n".join(md) + "\n", page


def write_delivery(out_dir, stem, md_text, html_text):
    out_real = os.path.realpath(out_dir)
    if os.path.commonpath([out_real, REPO]) == REPO:
        raise SystemExit(f"refusing to write deliverables inside the repo ({REPO}) — pick an outside directory")
    os.makedirs(out_real, exist_ok=True)
    md_path = os.path.join(out_real, f"{stem}.md")
    html_path = os.path.join(out_real, f"{stem}.html")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_text)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_text)
    return md_path, html_path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report", nargs="?", help="single report.json to render")
    ap.add_argument("--compare", nargs="+", metavar="REPORT",
                    help="two or more (any number of) report.json files to align into a decision matrix")
    ap.add_argument("--self", dest="self_report", help="our own product's self-audit report.json (highlighted in matrix)")
    ap.add_argument("--walkthrough", help="optional walkthrough.md file to embed in single-report Markdown")
    ap.add_argument("--title", help="custom title for comparison matrix")
    ap.add_argument("--out", help="output directory outside this repo (writes .md and .html)")
    ap.add_argument("--stdout", action="store_true", help="print Markdown to stdout")
    a = ap.parse_args()

    try:
        if a.compare or a.self_report:
            reps = [load_validated(p) for p in (a.compare or [])]
            self_rep = load_validated(a.self_report) if a.self_report else None
            md_text, html_text = render_comparison(reps, self_report=self_rep,
                                                   title=a.title or "Cross-Product Decision Matrix")
            stem = "comparison"
        elif a.report:
            rep = load_validated(a.report)
            wt_md = open(a.walkthrough, encoding="utf-8").read() if a.walkthrough else None
            md_text, html_text = render_single(rep, walkthrough_md=wt_md)
            stem = "report"
        else:
            ap.error("provide either a single report.json or --compare / --self")
    except (OSError, ValueError) as exc:
        sys.exit(f"render_report failed: {exc}")

    if a.stdout or not a.out:
        print(md_text, end="")
    if a.out:
        md_p, html_p = write_delivery(a.out, stem, md_text, html_text)
        print(f"{html_p}  (offline decision view)", file=sys.stderr if a.stdout else sys.stdout)
        print(f"{md_p}    (pasteable Markdown)", file=sys.stderr if a.stdout else sys.stdout)


if __name__ == "__main__":
    main()
