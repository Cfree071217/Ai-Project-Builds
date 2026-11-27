"""
Commentary generation with a numeric grounding gate.

Flow per driver:
  facts (structured, all numbers pre-formatted)
    -> prompt -> LLM (optional) -> grounding check -> accept
                                          or, after two failures,
                                          deterministic template (flagged)
If no LLM function is supplied, the deterministic template is used directly.

Grounding rule: every number in the commentary must appear verbatim in the facts the
model was given. This catches invented or mis-copied figures. It does NOT verify that
the stated cause is true; causes are always marked "to be confirmed with owner".
"""
import os, re, json, urllib.request

MONTHS = ["", "January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]
NUM_RE = re.compile(r"\$?\d[\d,]*\.?\d*[KMB%]?")


def money(x, sign=False):
    a = abs(x)
    s = f"${a/1e6:.1f}M" if a >= 1e6 else f"${a/1e3:,.0f}K"
    if sign:
        s = ("+" if x > 0 else "-") + s
    return s


def pct(x, d=1):
    return f"{abs(x)*100:.{d}f}%"


def period_label(p, year=2026):
    return f"{MONTHS[p]} {year}"


def build_fact(d, idx):
    """Turn a driver dict into a fact record with preformatted numbers."""
    f = dict(id=f"D{idx}", level=d["level"], line_item=d["line_item"], effect=d["effect"],
             direction=d["direction"], period=period_label(d["period"]))
    fm = {"amount": money(d["amount"]), "ytd": money(d["ytd"]), "months": str(d["months_persisting"])}
    if d["level"] == "gross_profit":
        fm["pct_of_budget_gp"] = pct(d["pct_of_budget_gp"])
        if d["effect"] == "price":
            fm.update(price_actual=f"${d['a_price']:,.0f}", price_budget=f"${d['b_price']:,.0f}",
                      price_change=pct(d["a_price"] / d["b_price"] - 1))
        elif d["effect"] == "volume":
            fm.update(units_actual=f"{d['a_units']:,.0f}", units_budget=f"{d['b_units']:,.0f}",
                      units_change=pct(d["a_units"] / d["b_units"] - 1))
        elif d["effect"] == "cost":
            fm.update(cost_actual=f"${d['a_cost']:,.0f}", cost_budget=f"${d['b_cost']:,.0f}",
                      cost_change=pct(d["a_cost"] / d["b_cost"] - 1))
    else:
        fm.update(budget=money(d["budget"]), actual=money(d["actual"]), pct_of_budget=pct(d["pct_of_budget"], 0))
        fm["next_period_reversal"] = money(d["next_period_reversal"])
    f["fmt"] = fm
    allowed = set()
    for v in list(fm.values()) + [f["period"]]:
        allowed.update(_norm(t) for t in NUM_RE.findall(v))
    f["allowed"] = sorted(allowed)
    return f


def _norm(tok):
    return tok.replace(",", "").rstrip(".")


def check_grounding(text, fact):
    """Return list of numbers in `text` not present in the fact's allowed set."""
    allowed = set(fact["allowed"])
    bad = []
    for t in NUM_RE.findall(text):
        n = _norm(t)
        if n and n not in allowed:
            bad.append(t)
    return bad


# ----------------------------------------------------------------- template (deterministic)
def template_commentary(f):
    m, fm = f["fmt"], f["fmt"]
    fav = f["direction"] == "favorable"
    word = "favorable" if fav else "unfavorable"
    who, per = f["line_item"], f["period"]
    persist = ""
    if int(fm["months"]) >= 2:
        persist = f" The effect has persisted for {fm['months']} consecutive months."
    tail = " Business owner to confirm the underlying cause."
    if f["level"] == "gross_profit":
        base = f"{who}: {fm['amount']} {word} gross profit impact in {per} ({fm['pct_of_budget_gp']} of segment budget gross profit; {fm['ytd']} year to date)."
        if f["effect"] == "price":
            return (f"{base} Realized price was {fm['price_actual']} per unit against a budget of {fm['price_budget']}, "
                    f"a {fm['price_change']} difference.{persist}{tail}")
        if f["effect"] == "volume":
            return (f"{base} Volume was {fm['units_actual']} units against a budget of {fm['units_budget']}, "
                    f"a {fm['units_change']} difference.{persist}{tail}")
        return (f"{base} Unit cost was {fm['cost_actual']} against a budget of {fm['cost_budget']}, "
                f"a {fm['cost_change']} difference.{persist}{tail}")
    base = f"{who}: {fm['actual']} actual against {fm['budget']} budget in {per}, {fm['amount']} {word} ({fm['pct_of_budget']} of budget; {fm['ytd']} year to date)."
    if f["effect"] == "timing":
        return (f"{base} Classified as timing: the forecast shows {fm['next_period_reversal']} of offsetting variance "
                f"in later periods, so no full-year impact is expected if the forecast holds. Business owner to confirm the new spend date.")
    if f["effect"] == "run_rate":
        return (f"{base} Classified as run-rate: the variance has been material for {fm['months']} consecutive months, "
                f"so it is likely to continue without action.{tail}")
    if f["effect"] == "one_time":
        return (f"{base} Classified as one-time: prior months were close to budget and the forecast shows no reversal. "
                f"Confirm nature and whether any further cost is expected.")
    return f"{base} Not classified automatically; analyst review required."


# ----------------------------------------------------------------- LLM path
SYSTEM_PROMPT = (
    "You are a senior FP&A analyst writing variance commentary for a CFO. "
    "Write exactly two sentences. Use ONLY the facts provided. Copy every number exactly as written in "
    "'formatted_facts'; never compute, round or invent a number. Do not state a cause of the variance; "
    "say the business owner should confirm it. Plain text, no markdown."
)


def build_prompt(f):
    payload = {k: f[k] for k in ("level", "line_item", "effect", "direction", "period")}
    payload["formatted_facts"] = f["fmt"]
    return json.dumps(payload, indent=1)


def call_claude(prompt, system=SYSTEM_PROMPT, model=None, api_key=None, timeout=60):
    """Minimal Anthropic Messages API call using only the standard library. Requires ANTHROPIC_API_KEY."""
    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY not set")
    body = json.dumps({
        "model": model or os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5"),
        "max_tokens": 300, "system": system,
        "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, method="POST", headers={
        "content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read())
    return "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text").strip()


def generate(f, llm_fn=None, max_attempts=2):
    """Return dict(text, source, grounded, issues). Never returns ungrounded LLM text."""
    issues = []
    if llm_fn is not None:
        for attempt in range(max_attempts):
            try:
                text = llm_fn(build_prompt(f))
            except Exception as e:                      # network, auth, rate limit
                issues.append(f"attempt {attempt+1}: LLM error {type(e).__name__}")
                continue
            bad = check_grounding(text, f)
            if not bad:
                return dict(text=text, source="llm", grounded=True, issues=issues)
            issues.append(f"attempt {attempt+1}: ungrounded numbers {bad}")
        text = template_commentary(f)
        return dict(text=text, source="template_fallback", grounded=not check_grounding(text, f), issues=issues)
    text = template_commentary(f)
    return dict(text=text, source="template", grounded=not check_grounding(text, f), issues=issues)
