import sys, pathlib, sqlite3
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
import pytest
from generate_data import generate
from variance import analyze, sales_df
from commentary import build_fact, generate as gen, check_grounding, template_commentary
from evaluate import score
from review import write_queue, finalize


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    return generate(str(tmp_path_factory.mktemp("d") / "t.db"))


@pytest.fixture(scope="module")
def res(db):
    return analyze(db, 10)


def test_bridge_reconciles_month_and_ytd(res):
    assert abs(res["bridge_month"]["check"]) < 1e-6
    assert abs(res["bridge_ytd"]["check"]) < 1e-6


def test_segment_effects_sum_to_gp_variance(db):
    con = sqlite3.connect(db)
    df = sales_df(con, 1, 10)
    total = df.price_eff.sum() + df.cost_eff.sum() + df.vol_eff.sum()
    assert total == pytest.approx(df.a_gp.sum() - df.b_gp.sum(), abs=1e-6)


def test_detects_all_injected_drivers_without_false_positives(db, res):
    s = score(db, res)
    assert s["recall"] == 1.0 and s["precision"] == 1.0
    assert s["opex_classification_accuracy"] == 1.0


def test_template_commentary_is_grounded(res):
    for i, d in enumerate(res["gp_drivers"] + res["opex_items"], 1):
        f = build_fact(d, i)
        assert check_grounding(template_commentary(f), f) == []


def test_invented_number_is_rejected_and_falls_back(res):
    f = build_fact(res["gp_drivers"][0], 1)
    bad = template_commentary(f).replace(f["fmt"]["amount"], "$999K")
    out = gen(f, llm_fn=lambda p: bad)
    assert out["source"] == "template_fallback" and out["grounded"]
    assert any("ungrounded" in x for x in out["issues"])


def test_llm_error_falls_back(res):
    f = build_fact(res["gp_drivers"][0], 1)
    def boom(p): raise TimeoutError()
    assert gen(f, llm_fn=boom)["source"] == "template_fallback"


def test_review_gate_only_publishes_approved(res, tmp_path):
    items = []
    for i, d in enumerate(res["gp_drivers"][:3], 1):
        f = build_fact(d, i)
        items.append(dict(driver=d, fact=f, gen=gen(f)))
    q = tmp_path / "q.csv"
    write_queue(items, str(q))
    rows = q.read_text().splitlines()
    rows[1] = rows[1].replace(",pending,", ",approve,")
    rows[2] = rows[2].replace(",pending,,", ",edit,Edited text,")
    q.write_text("\n".join(rows) + "\n")
    published, skipped = finalize(str(q))
    assert len(published) == 2 and len(skipped) == 1
    assert published[1][2] == "Edited text"
