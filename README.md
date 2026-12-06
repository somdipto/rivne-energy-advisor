# RivneEnergy Advisor

An agentic energy-advisory assistant for residents of Rivne, Ukraine, built for
the **Zyrelyx Global AI Hackathon (Dec 1-7, 2026 sprint)** by Dan Lab.

## Design rule

**The language model never computes.** Every number in an answer is produced by
`engine.py` - a deterministic, unit-tested Python module implementing tariff,
subsidy and savings calculations. The LLM layer only retrieves, explains and
cites. If the LLM endpoint fails or times out, a deterministic template
explanation serves the same computed numbers, so the advice is always correct.

## Architecture

```
question -> advisor.py (intent route)
         -> engine.py (deterministic calculations, pure Python)
         -> rag.py    (pure-Python TF-IDF retrieval over corpus/)
         -> LLM (free-tier HF Inference) OR template fallback
         -> Gradio UI (app.py, HF Spaces SDK) with cited sources + raw engine JSON
```

## Run locally

```
pip install -r requirements.txt
python app.py  # serves the Gradio UI on port 7860
```

Optional: set `HF_TOKEN` (free Hugging Face token) and `HF_MODEL` for the LLM
explanation layer. Without a token the app runs fully on template explanations.

## Tests

```
python3 -m pytest test_engine.py -q
```

## Demo data disclosure

All tariff, subsidy and saving figures in `engine.py` and `corpus/` are
**illustrative sample data authored for this prototype**. They are not official
Rivne or Ukraine tariffs. The point of the prototype is the architecture:
deterministic computation + cited retrieval + LLM explanation.

## Third-party components

- Gradio (Apache-2.0) for the UI (also the Hugging Face Spaces SDK).
- Hugging Face Inference API (free tier) for the optional explanation model
  (default Qwen/Qwen2.5-1.5B-Instruct, Apache-2.0).
- No other runtime dependencies; retrieval is implemented from scratch.

All application code, prompts and corpus text in this repository were written
during the Dec 1-7, 2026 sprint window.
