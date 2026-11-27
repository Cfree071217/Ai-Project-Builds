"""
Score the engine against the injected ground truth and test the grounding gate.
Caveat: the truth was injected by this repo's own generator, so this is a regression test of the
logic, not evidence the engine works on real ledgers.
"""
import sqlite3, json
from commentary import build_fact, generate


def score(db_path, res):
    con = sqlite3.connect(db_path)
    truth = con.execute("SELECT item_id, level, line_item, effect, direction FROM ground_truth").fetchall()
    con.close()
    found = {}
    for d in res["gp_drivers"]:
        found[("gross_profit", d["key"], d["effect"])] = d["direction"][0].upper()
    for d in res["opex_items"]:
        found[("opex", d["key"], d["effect"])] = d["direction"][0].upper()
    truth_keys = {(lv, li, ef): dr for _, lv, li, ef, dr in truth}
    tp = [k for k in truth_keys if k in found]
    fp = [k for k in found if k not in truth_keys]
    fn = [k for k in truth_keys if k not in found]
    dir_ok = [k for k in tp if found[k] == truth_keys[k]]
    opex_truth = [k for k in truth_keys if k[0] == "opex"]
    opex_cls_ok = [k for k in opex_truth if k in found]
    return dict(truth_items=len(truth_keys), detected=len(tp), false_positives=[list(k) for k in fp],
                missed=[list(k) for k in fn], direction_correct=len(dir_ok),
                precision=len(tp) / (len(tp) + len(fp)) if (tp or fp) else 0,
                recall=len(tp) / len(truth_keys),
                opex_classification_accuracy=len(opex_cls_ok) / len(opex_truth))


def test_gate(res):
    """Feed the gate deliberately bad model outputs and confirm the fallback engages."""
    f = build_fact(res["gp_drivers"][0], 1)
    from commentary import template_commentary
    good = template_commentary(f)
    cases = {
        "invented_number": lambda p: good.replace(f["fmt"]["amount"], "$250K"),
        "faithful_copy": lambda p: good,
        "api_error": lambda p: (_ for _ in ()).throw(RuntimeError("boom")),
    }
    out = {}
    for name, fn in cases.items():
        g = generate(f, llm_fn=fn)
        out[name] = dict(source=g["source"], grounded=g["grounded"], issues=g["issues"])
    return out


def summary_text(s, gate):
    lines = [f"Injected drivers: {s['truth_items']}   Detected: {s['detected']}   Missed: {len(s['missed'])}   "
             f"False positives: {len(s['false_positives'])}",
             f"Precision {s['precision']:.0%}   Recall {s['recall']:.0%}   Direction correct on {s['direction_correct']} of {s['detected']}   "
             f"Opex classification accuracy {s['opex_classification_accuracy']:.0%}",
             "Grounding gate test (fake model outputs): " +
             "; ".join(f"{k} -> {v['source']}" for k, v in gate.items())]
    return "\n".join(lines)
