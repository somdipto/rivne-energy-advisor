"""Tiny pure-Python retrieval (no dependencies) over the demo corpus.

TF-IDF cosine over word unigrams+bigrams. Returns cited passages so every
explanation can point at the source document it used.
"""
import math, os, re

def _tokens(text):
    words = re.findall(r"[a-z0-9%]+", text.lower())
    return words + [f"{words[i]}_{words[i+1]}" for i in range(len(words) - 1)]

class Corpus:
    def __init__(self, folder):
        self.docs = []
        for fn in sorted(os.listdir(folder)):
            if fn.endswith(".md"):
                text = open(os.path.join(folder, fn), encoding="utf-8").read()
                # passage = bullet/paragraph chunk
                for chunk in re.split(r"\n\s*\n|(?=^- )", text, flags=re.M):
                    chunk = chunk.strip()
                    if len(chunk) > 30:
                        self.docs.append({"source": fn, "text": chunk})
        self._vecs = [self._tf(d["text"]) for d in self.docs]
        self._df = {}
        for v in self._vecs:
            for t in v:
                self._df[t] = self._df.get(t, 0) + 1
        self._n = len(self._vecs)

    def _tf(self, text):
        tf = {}
        for t in _tokens(text):
            tf[t] = tf.get(t, 0) + 1
        return tf

    def _vec(self, tf):
        v = {}
        for t, f in tf.items():
            idf = math.log((self._n + 1) / (self._df.get(t, 0) + 1)) + 1
            v[t] = f * idf
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    def search(self, query, k=3):
        q = self._vec(self._tf(query))
        scored = []
        for d, tf in zip(self.docs, self._vecs):
            dv = self._vec(tf)
            dot = sum(q[t] * dv.get(t, 0.0) for t in q)
            scored.append((dot, d))
        scored.sort(key=lambda x: -x[0])
        return [{"source": d["source"], "text": d["text"], "score": round(s, 3)}
                for s, d in scored[:k] if s > 0.02]
