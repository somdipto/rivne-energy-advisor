import os, json
import streamlit as st
from advisor import answer
from rag import Corpus

st.set_page_config(page_title="RivneEnergy Advisor", page_icon="⚡")
st.title("⚡ RivneEnergy Advisor")
st.caption("Hackathon prototype · demo tariff data · the language model never computes: every number comes from the deterministic engine.")

@st.cache_resource
def load_corpus():
    return Corpus(os.path.join(os.path.dirname(os.path.abspath(__file__)), "corpus"))

corpus = load_corpus()

if "history" not in st.session_state:
    st.session_state.history = []

for turn in st.session_state.history:
    with st.chat_message("user"):
        st.write(turn["q"])
    with st.chat_message("assistant"):
        r = turn["r"]
        st.markdown(r["explanation"])
        with st.expander("Computed results (engine JSON)"):
            st.json(r["results"])
        if r["passages"]:
            with st.expander("Retrieved sources"):
                for p in r["passages"]:
                    st.markdown(f"**{p['source']}** (score {p['score']})")
                    st.caption(p["text"][:500])
        st.caption("Explanation by LLM (free-tier HF Inference)" if r["llm_used"]
                   else "Explanation by deterministic template (LLM unavailable)")

q = st.chat_input("Ask about your bill, the cheapest tariff, subsidies, or savings…")
if q:
    st.session_state.history.append({"q": q, "r": answer(q, corpus)})
    st.rerun()

with st.sidebar:
    st.header("Try")
    for ex in ["What will my bill be for 420 kWh?",
               "Which tariff is cheapest for 350 kWh per month?",
               "Am I eligible for a subsidy, income 12000 for 4 people?",
               "How much do I save if I reduce 500 kWh by 20%?"]:
        if st.button(ex):
            st.session_state.history.append({"q": ex, "r": answer(ex, corpus)})
            st.rerun()
