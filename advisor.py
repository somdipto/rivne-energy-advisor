"""Agent layer: routes a resident's question to the deterministic engine,
retrieves cited passages, and asks the LLM only to EXPLAIN and cite.

If the LLM endpoint fails or times out, a template explanation is used,
so the advisory answer always carries correct engine numbers.
"""
import re, json, os, urllib.request
from engine import estimate_bill, compare_plans, check_subsidies, savings_from_reduction
from rag import Corpus

SYSTEM = ("You are the explanation layer of an energy advisory assistant for "
          "residents of Rivne, Ukraine. You NEVER compute numbers. You are given "
          "computed results as JSON and retrieved source passages. Explain them "
          "in plain, warm language in at most 120 words, cite the source file "
          "names you used, and end with one practical next step. The corpus is "
          "demo data; say figures are illustrative if asked about accuracy.")

def _hf_generate(prompt: str, timeout: int = 25) -> str:
    """Free-tier Hugging Face Inference API. Raises on any failure."""
    token = os.environ.get("HF_TOKEN", "")
    model = os.environ.get("HF_MODEL", "Qwen/Qwen2.5-1.5B-Instruct")
    req = urllib.request.Request(
        f"https://api-inference.huggingface.co/models/{model}/v1/chat/completions",
        data=json.dumps({"model": model, "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": prompt}], "max_tokens": 220}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read())
    return out["choices"][0]["message"]["content"].strip()

def _template_explanation(kind: str, results: dict, passages: list) -> str:
    cites = ", ".join(sorted({p["source"] for p in passages})) or "the built-in tariff tables"
    r = results
    if kind == "compare":
        lines = [f"{i+1}. {x['plan']}: {x['total_uah']:.0f} UAH/month" for i, x in enumerate(r["plans"])]
        best = r["plans"][0]
        body = ("For your consumption, the cheapest option is "
                f"{best['plan']} at {best['total_uah']:.0f} UAH per month, saving "
                f"{best['savings_vs_most_expensive']:.0f} UAH monthly against the most expensive plan.\n"
                + "\n".join(lines))
    elif kind == "subsidy":
        if r["subsidies"]:
            body = "You appear eligible for:\n" + "\n".join(
                f"- {s['label']} ({s['basis']}): {s['benefit']}" for s in r["subsidies"])
        else:
            body = "Under the demo rules you do not appear eligible for income-tested support right now."
    elif kind == "savings":
        body = (f"Cutting consumption by {r['pct']}% lowers the monthly bill from "
                f"{r['before_uah']:.0f} to {r['after_uah']:.0f} UAH - about "
                f"{r['monthly_saving_uah']:.0f} UAH/month ({r['yearly_saving_uah']:.0f} UAH/year).")
    else:  # bill
        body = (f"Your estimated bill is {r['total']:.0f} UAH this month:\n" + "\n".join(
            f"- {l['label']}: {l['amount_uah']:.2f} UAH" for l in r["lines"]))
    return body + f"\n\nSources: {cites}."

def answer(question: str, corpus: Corpus, use_llm: bool = True) -> dict:
    q = question.lower()
    nums = [float(x) for x in re.findall(r"\d+(?:\.\d+)?", q)]
    kwh = nums[0] if nums else 350.0
    passages = corpus.search(question)
    if re.search(r"cheapest|which (plan|tariff)|compare|switch", q):
        kind = "compare"; results = {"plans": compare_plans(kwh)}
    elif re.search(r"subsid|discount|grant|benefit|support|veteran", q):
        kind = "subsidy"; results = {"subsidies": check_subsidies(nums[0] if nums else 10000, int(nums[1]) if len(nums) > 1 else 3)}
    elif re.search(r"save|saving|reduce|cut|lower", q):
        pct = nums[1] if len(nums) > 1 else 15.0
        s = savings_from_reduction(kwh, pct)
        kind = "savings"; results = {**s, "pct": pct}
    else:
        b = estimate_bill(kwh)
        kind = "bill"; results = {"total": b.total, "lines": [vars(l) for l in b.lines]}
    prompt = (f"Resident question: {question}\n\nComputed results (JSON): "
              f"{json.dumps(results, ensure_ascii=False)}\n\nRetrieved passages:\n"
              + "\n".join(f"[{p['source']}] {p['text'][:400]}" for p in passages))
    llm_ok, explanation = False, None
    if use_llm:
        try:
            explanation = _hf_generate(prompt); llm_ok = True
        except Exception:
            pass
    if not explanation:
        explanation = _template_explanation(kind, results, passages)
    return {"kind": kind, "results": results, "passages": passages,
            "explanation": explanation, "llm_used": llm_ok}
