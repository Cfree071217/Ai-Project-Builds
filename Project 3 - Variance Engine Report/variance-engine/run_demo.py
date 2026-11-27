"""End to end: generate data -> analyze -> commentary -> report + review queue -> evaluate.
Usage: python run_demo.py [--llm]     (--llm needs ANTHROPIC_API_KEY; default is the deterministic template)"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent / "src"))
from generate_data import generate
from variance import analyze
from commentary import build_fact, generate as gen_comment, call_claude
from report import render
from review import write_queue
from evaluate import score, test_gate, summary_text

OUT = pathlib.Path(__file__).parent / "outputs"
PERIOD = 10


def main(use_llm=False):
    OUT.mkdir(exist_ok=True)
    db = generate(str(OUT / "atlas.db"))
    res = analyze(db, PERIOD)
    items = []
    for i, d in enumerate(res["gp_drivers"] + res["opex_items"], 1):
        f = build_fact(d, i)
        g = gen_comment(f, llm_fn=call_claude if use_llm else None)
        items.append(dict(driver=d, fact=f, gen=g))
    s = score(db, res)
    gate = test_gate(res)
    summ = summary_text(s, gate)
    render(res, items, str(OUT / "variance_report.html"), summ)
    write_queue(items, str(OUT / "review_queue.csv"))
    json.dump(dict(score=s, gate=gate, grounded_all=all(it["gen"]["grounded"] for it in items),
                   sources=sorted({it["gen"]["source"] for it in items}),
                   bridge_month={k: round(v, 2) for k, v in res["bridge_month"].items()},
                   bridge_ytd={k: round(v, 2) for k, v in res["bridge_ytd"].items()}),
              open(OUT / "eval_results.json", "w"), indent=1)
    with open(OUT / "prompts.jsonl", "w") as fh:
        from commentary import build_prompt
        for it in items:
            fh.write(json.dumps(dict(id=it["fact"]["id"], prompt=build_prompt(it["fact"]))) + "\n")
    print(summ)
    print("Outputs written to", OUT)


if __name__ == "__main__":
    main("--llm" in sys.argv)
