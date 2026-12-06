import os, json
import gradio as gr
from advisor import answer
from rag import Corpus

corpus = Corpus(os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus"))

EXAMPLES = [
    "What will my bill be for 420 kWh?",
    "Which tariff is cheapest for 350 kWh per month?",
    "Am I eligible for a subsidy, income 12000 for 4 people?",
    "How much do I save if I reduce 500 kWh by 20%?",
]

def respond(message, history):
    r = answer(message, corpus)
    out = r["explanation"]
    out += "\n\n<details><summary>Computed results (engine JSON)</summary>\n\n```json\n" \
        + json.dumps(r["results"], ensure_ascii=False, indent=2)[:1200] + "\n```\n</details>"
    if r["passages"]:
        out += "\n<details><summary>Retrieved sources</summary>\n\n" + "\n".join(
            f"- **{p['source']}** (score {p['score']}): {p['text'][:220]}" for p in r["passages"]) + "\n</details>"
    out += "\n\n*Explanation by " + ("LLM (free-tier HF Inference)*" if r["llm_used"] else "deterministic template (LLM unavailable)*")
    return out

demo = gr.ChatInterface(
    fn=respond,
    title="⚡ RivneEnergy Advisor",
    description=("Hackathon prototype (Zyrelyx Global AI Hackathon, Dec 2026, Dan Lab). "
                 "Demo tariff data. **The language model never computes**: every number comes "
                 "from a deterministic, unit-tested engine; the LLM only retrieves, explains and cites."),
    examples=EXAMPLES,
)

if __name__ == "__main__":
    demo.launch()
