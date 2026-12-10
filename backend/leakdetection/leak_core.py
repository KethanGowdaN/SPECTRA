import json
import re
from math import comb

from rapidfuzz import fuzz, process


def load_data(bank_file="bank.json", papers_file="papers.json"):
    with open(bank_file) as f:
        bank = {int(k): v for k, v in json.load(f).items()}
    with open(papers_file) as f:
        papers = {int(k): set(v) for k, v in json.load(f).items()}
    return bank, papers


def clean(text):
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).strip()


def tail_prob(k, n, p):
    # chance of getting k or more matches just by luck
    if k <= 0:
        return 1.0
    return sum(comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))


def confidence(adj_p):
    if adj_p < 1e-9:
        return "High"
    if adj_p < 1e-4:
        return "Medium"
    if adj_p < 0.05:
        return "Low"
    return "Uncertain"


class LeakTracer:
    def __init__(self, bank, papers, threshold=70):
        self.bank = bank
        self.papers = papers
        self.threshold = threshold
        self.ids = list(bank)
        self.texts = [clean(bank[i]["text"]) for i in self.ids]

        # how many papers each question appears in
        self.appear = {}
        for qs in papers.values():
            for q in qs:
                self.appear[q] = self.appear.get(q, 0) + 1

        paper_size = len(next(iter(papers.values())))
        self.p_paper = paper_size / len(bank)

        # how many questions each setter wrote
        self.setter_items = {}
        for info in bank.values():
            s = info["setter"]
            self.setter_items[s] = self.setter_items.get(s, 0) + 1

    # Step 1: match leaked questions to our bank (tolerates edited words)
    def match(self, leaked):
        matched = set()
        unmatched = []
        for q in leaked:
            r = process.extractOne(clean(q), self.texts,
                                   scorer=fuzz.token_sort_ratio,
                                   score_cutoff=self.threshold)
            if r:
                matched.add(self.ids[r[2]])
            else:
                unmatched.append(q)
        return matched, unmatched

    # Step 2: find the centres (up to 3) whose papers best explain the leak
    def find_centres(self, matched, max_sources=3):
        remaining = set(matched)
        suspects = []
        for _ in range(max_sources):
            if not remaining:
                break
            best, best_score = None, 0
            for c, qs in self.papers.items():
                hit = remaining & qs
                if not hit:
                    continue
                score = sum(1 / self.appear[q] for q in hit)   # rare questions count more
                if score > best_score:
                    best, best_score = c, score
            if best is None:
                break
            covered = remaining & self.papers[best]
            k, n = len(covered), len(remaining)
            adj_p = min(1.0, tail_prob(k, n, self.p_paper) * len(self.papers))
            conf = confidence(adj_p)
            if suspects and conf == "Uncertain":
                break
            suspects.append({"centre": best, "matched": k,
                             "confidence": conf, "chance_p": adj_p})
            remaining -= covered
        return suspects

    # Step 3: check if the leak comes from one setter's memory
    def find_setter(self, matched):
        n = len(matched)
        counts = {}
        for q in matched:
            s = self.bank[q]["setter"]
            counts[s] = counts.get(s, 0) + 1
        best = None
        for s, k in counts.items():
            p = self.setter_items[s] / len(self.bank)
            adj_p = min(1.0, tail_prob(k, n, p) * len(self.setter_items))
            if best is None or adj_p < best["chance_p"]:
                best = {"setter": s, "matched": k,
                        "confidence": confidence(adj_p), "chance_p": adj_p}
        return best

    # The one function Member 4 calls
    def trace(self, leaked):
        matched, unmatched = self.match(leaked)
        suspects = self.find_centres(matched)
        setter = self.find_setter(matched) if matched else None

        centre_ok = [s for s in suspects if s["confidence"] != "Uncertain"]
        centre_strong = bool(suspects) and suspects[0]["confidence"] in ("High", "Medium")
        setter_strong = setter is not None and setter["confidence"] in ("High", "Medium")

        if not matched:
            verdict = "Cannot attribute: no leaked question matches our bank (likely fabricated)."
        elif centre_strong:
            verdict = "Likely source centre(s): " + ", ".join(
                f"{s['centre']} ({s['confidence']})" for s in centre_ok)
        elif setter_strong:
            verdict = (f"Likely setter memory: setter {setter['setter']} "
                       f"({setter['confidence']}). No single paper explains the leak.")
        elif centre_ok:
            verdict = "Weak evidence only: " + ", ".join(
                f"{s['centre']} ({s['confidence']})" for s in centre_ok)
        else:
            verdict = "Uncertain: not enough evidence to name a source."
