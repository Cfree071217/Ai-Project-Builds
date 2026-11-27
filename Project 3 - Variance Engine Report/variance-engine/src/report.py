"""Self-contained HTML variance report with waterfall chart and review-queue table."""
import io, base64, html
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from commentary import money, period_label


def waterfall_png(b, title):
    steps = [("Budget GP", b["budget_gp"], "total"), ("Volume", b["volume"], "d"), ("Mix", b["mix"], "d"),
             ("Price", b["price"], "d"), ("Unit cost", b["cost"], "d"), ("Actual GP", b["actual_gp"], "total")]
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=130)
    run = 0.0
    lo = min(b["budget_gp"], b["actual_gp"]) * 0.97
    for i, (lab, v, kind) in enumerate(steps):
        if kind == "total":
            ax.bar(i, v - lo, bottom=lo, color="#1F3864")
            run = v
            ax.text(i, v + (b["budget_gp"] * 0.002), f"${v/1e6:.2f}M", ha="center", va="bottom", fontsize=8)
        else:
            col = "#2E7D32" if v >= 0 else "#C62828"
            ax.bar(i, abs(v), bottom=min(run, run + v), color=col)
            ax.text(i, max(run, run + v) + (b["budget_gp"] * 0.002), money(v, sign=True), ha="center", va="bottom", fontsize=8)
            run += v
    ax.set_xticks(range(len(steps)))
    ax.set_xticklabels([s[0] for s in steps], fontsize=8)
    ax.set_ylim(lo, max(b["budget_gp"], b["actual_gp"]) * 1.012)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, _: f"${x/1e6:.2f}M"))
    ax.tick_params(axis="y", labelsize=8)
    ax.set_title(title + " (axis truncated)", fontsize=10, loc="left")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    buf = io.BytesIO()
    fig.tight_layout()
    fig.savefig(buf, format="png")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


CSS = """
body{font-family:Arial,Helvetica,sans-serif;max-width:1050px;margin:24px auto;padding:0 16px;color:#222}
h1{color:#1F3864;margin-bottom:2px}h2{color:#1F3864;border-bottom:2px solid #1F3864;padding-bottom:4px;margin-top:32px}
.sub{color:#666;font-size:13px}table{border-collapse:collapse;width:100%;font-size:13px;margin:8px 0}
th{background:#1F3864;color:#fff;padding:6px;text-align:left}td{border-bottom:1px solid #ddd;padding:6px;vertical-align:top}
.fav{color:#2E7D32;font-weight:bold}.unf{color:#C62828;font-weight:bold}
.pill{display:inline-block;padding:1px 8px;border-radius:10px;font-size:11px;background:#eee}
.ok{background:#C6E0B4}.warn{background:#FFE699}.pending{background:#D9E1F2}
.note{background:#FFF8E1;border-left:4px solid #F9A825;padding:8px 12px;font-size:13px}
"""


def render(res, items, path, eval_summary=None):
    p = res["period"]
    b_m, b_y = res["bridge_month"], res["bridge_ytd"]
    img_m = waterfall_png(b_m, f"{period_label(p)}: gross profit bridge, budget to actual")
    img_y = waterfall_png(b_y, f"Year to date through {period_label(p)}: gross profit bridge")
    h = [f"<html><head><meta charset='utf-8'><title>Variance report</title><style>{CSS}</style></head><body>",
         "<h1>Atlas Fluid Systems: Variance Report</h1>",
         f"<div class='sub'>{period_label(p)} and year to date. SYNTHETIC DATA. Commentary is a draft awaiting analyst review.</div>",
         "<h2>Gross profit bridge</h2>",
         f"<img src='data:image/png;base64,{img_m}'/> <img src='data:image/png;base64,{img_y}'/>",
         f"<div class='sub'>Bridge reconciles to zero: month difference {b_m['check']:.6f}, YTD difference {b_y['check']:.6f}.</div>",
         "<h2>Review queue</h2>",
         "<div class='note'>Every item is <b>pending</b>. Nothing leaves this queue until an analyst approves or edits it. "
         "Grounding check = every number in the text appears in the structured facts. It does not prove the cause is correct.</div>",
         "<table><tr><th>ID</th><th>Item</th><th>Type</th><th>Impact</th><th>Draft commentary</th><th>Source</th><th>Grounded</th><th>Status</th></tr>"]
    for it in items:
        f, g = it["fact"], it["gen"]
        cls = "fav" if f["direction"] == "favorable" else "unf"
        amt = it["driver"]["amount"]
        h.append(
            f"<tr><td>{f['id']}</td><td>{html.escape(f['line_item'])}</td><td>{f['effect'].replace('_', ' ')}</td>"
            f"<td class='{cls}'>{money(amt, sign=True)}</td><td>{html.escape(g['text'])}</td>"
            f"<td><span class='pill'>{g['source']}</span></td>"
            f"<td><span class='pill {'ok' if g['grounded'] else 'warn'}'>{'pass' if g['grounded'] else 'FAIL'}</span></td>"
            f"<td><span class='pill pending'>pending</span></td></tr>")
    h.append("</table>")
    if eval_summary:
        h.append("<h2>Evaluation against injected ground truth</h2>")
        h.append(f"<pre style='font-size:12px;background:#f6f6f6;padding:10px'>{html.escape(eval_summary)}</pre>")
    h.append("<p class='sub'>Sign convention: gross profit effects are impact on gross profit (positive = favorable). "
             "Opex variance shown as actual minus budget with favorable/unfavorable labels.</p></body></html>")
    open(path, "w").write("\n".join(h))
