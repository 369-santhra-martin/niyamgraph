"""Tiny supervised text encoder. Trained locally, no model downloads or API."""

from functools import lru_cache
import re
import numpy as np
from backend.store import TOPICS

LANGUAGE = [
    "paperwork archiving|store payment histories|file preservation",
    "client checks|know your customer|authenticate new clients",
    "security breach notification|alert cyberattack|report hack",
    "cash reserves|liquid funds|deposit cushion",
    "suspicious payments|flagged remittances|financial scams",
    "handle grievances|resolve disputes|customer redress",
    "solvency cushion|capital floor|own funds",
    "third party vendors|external contractors|supplier controls",
    "loan exposure|borrower assessment|collateral appraisal",
    "business continuity|restore systems|outage recovery",
    "auditor rotation|assurance findings|internal inspectors",
    "personal information|revoke permission|erase private data",
]


def tokens(text):
    return set(re.findall("[a-z]+", text.lower())) - set(
        "the for of banks must after within every a to and what in are".split()
    )


class Encoder:
    def __init__(self):
        examples = [
            (tokens(phrase), i)
            for i, topic in enumerate(TOPICS)
            for phrase in [*topic, *LANGUAGE[i].split("|")]
        ]
        self.index = {
            w: i for i, w in enumerate(sorted(set.union(*(x for x, _ in examples))))
        }
        x = np.stack([self.features(words) for words, _ in examples])
        target = np.eye(len(TOPICS))[[i for _, i in examples]]
        rng = np.random.default_rng(17)
        self.W = rng.normal(0, 0.1, (x.shape[1], 32))
        out = rng.normal(0, 0.1, (32, len(TOPICS)))
        for _ in range(180):
            hidden = np.tanh(x @ self.W)
            logits = hidden @ out
            p = np.exp(logits - logits.max(axis=1, keepdims=True))
            grad = (p / p.sum(axis=1, keepdims=True) - target) / len(x)
            self.W -= 1.4 * x.T @ ((grad @ out.T) * (1 - hidden**2))
            out -= 1.4 * hidden.T @ grad

    def features(self, words):
        x = np.zeros(len(self.index))
        for w in words:
            if w not in self.index and w + "s" in self.index:
                w += "s"
            elif w not in self.index and w.endswith("s"):
                w = w[:-1]
            # Only accept morphological variants present in the training vocabulary.
            if w not in self.index:
                for suffix, ending in (
                    ("ution", "ve"),
                    ("ication", "y"),
                    ("ation", "e"),
                    ("ed", "e"),
                    ("ed", ""),
                    ("ing", "e"),
                    ("ing", ""),
                ):
                    if w.endswith(suffix) and w[: -len(suffix)] + ending in self.index:
                        w = w[: -len(suffix)] + ending
                        break
            if w in self.index:
                x[self.index[w]] = 1
        return x / max(1, np.linalg.norm(x))

    def embed(self, text, *_):
        return [0.001, *np.tanh(self.features(tokens(text)) @ self.W).tolist()]


@lru_cache(maxsize=1)
def encoder():
    return Encoder()
