files = {}

files["make_data.py"] = r'''import json
import random
import string

random.seed(42)

NUM_Q = 3000
NUM_TOPICS = 10
NUM_SETTERS = 40
ITEMS_PER_SETTER = 75
NUM_CENTRES = 500
PAPER_SIZE = 90
PER_TOPIC = 9
MAX_PER_SETTER = 6
Q_PER_TOPIC = NUM_Q // NUM_TOPICS


def word():
    return "".join(random.choice(string.ascii_lowercase) for _ in range(random.randint(5, 9)))


def question():
    return " ".join(word() for _ in range(9)) + "?"


# Each setter wrote 75 items, spread randomly over the 10 topics
order = list(range(NUM_Q))
random.shuffle(order)
setter_of = {}
for pos, qid in enumerate(order):
    setter_of[qid] = pos // ITEMS_PER_SETTER

bank = {}
for qid in range(NUM_Q):
    bank[qid] = {"text": question(), "topic": qid // Q_PER_TOPIC, "setter": setter_of[qid]}

topic_pool = {t: list(range(t * Q_PER_TOPIC, (t + 1) * Q_PER_TOPIC)) for t in range(NUM_TOPICS)}


def make_paper():
    while True:
        chosen = []
        counts = {}
        ok = True
        for t in range(NUM_TOPICS):
            pool = topic_pool[t][:]
            random.shuffle(pool)
            picked = 0
            for q in pool:
                s = bank[q]["setter"]
                if counts.get(s, 0) < MAX_PER_SETTER:
                    chosen.append(q)
                    counts[s] = counts.get(s, 0) + 1
                    picked += 1
                    if picked == PER_TOPIC:
                        break
            if picked < PER_TOPIC:
                ok = False
                break
        if ok:
            return chosen


papers = {c: make_paper() for c in range(1, NUM_CENTRES + 1)}

# Checks
for c, qs in papers.items():
    assert len(qs) == PAPER_SIZE and len(set(qs)) == PAPER_SIZE
    for t in range(NUM_TOPICS):
        assert sum(1 for q in qs if bank[q]["topic"] == t) == PER_TOPIC
    sc = {}
    for q in qs:
        sc[bank[q]["setter"]] = sc.get(bank[q]["setter"], 0) + 1
    assert max(sc.values()) <= MAX_PER_SETTER

with open("bank.json", "w") as f:
    json.dump({str(k): v for k, v in bank.items()}, f)
with open("papers.json", "w") as f:
    json.dump({str(k): v for k, v in papers.items()}, f)

print("Questions:", len(bank))
print("Papers:", len(papers))
print("All checks passed: 90 questions, 9 per topic, max 6 per setter")
'''

files["leak_core.py"] = r'''import json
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

        return {
            "verdict": verdict,
            "suspects": suspects,
            "setter": setter,
            "leaked_total": len(leaked),
            "matched": len(matched),
            "unmatched": len(unmatched),
            "unmatched_pct": round(100 * len(unmatched) / max(1, len(leaked)), 1),
        }
'''

files["simulate.py"] = r'''import random
import string

from leak_core import LeakTracer, load_data

random.seed(7)
TRIALS = 20


def word():
    return "".join(random.choice(string.ascii_lowercase) for _ in range(random.randint(5, 9)))


def fake_question():
    return " ".join(word() for _ in range(9)) + "?"


def edit(text, rate=0.10):
    words = text.rstrip("?").split()
    words = [word() if random.random() < rate else w for w in words]
    return " ".join(words) + "?"


def pad(real_texts, total):
    # 10% of words edited, 20% decoys
    leak = [edit(t) for t in real_texts]
    while len(leak) < total:
        leak.append(fake_question())
    random.shuffle(leak)
    return leak


def make_leak(kind, bank, papers):
    total = random.randint(20, 90)
    real_n = total - int(0.2 * total)
    if kind == "single":
        c = random.choice(list(papers))
        qs = random.sample(sorted(papers[c]), real_n)
        return pad([bank[q]["text"] for q in qs], total), c
    if kind == "mixed":
        cs = random.sample(list(papers), 3)
        qs = set()
        for c in cs:
            qs |= set(random.sample(sorted(papers[c]), real_n // 3))
        return pad([bank[q]["text"] for q in qs], total), cs
    if kind == "setter":
        s = random.randint(0, 39)
        mine = [q for q in bank if bank[q]["setter"] == s]
        qs = random.sample(mine, min(real_n, len(mine)))
        return pad([bank[q]["text"] for q in qs], total), s
    return [fake_question() for _ in range(total)], None


bank, papers = load_data()
tracer = LeakTracer(bank, papers)

print("Running", TRIALS, "simulated leaks of each kind...\n")

ok = 0
for _ in range(TRIALS):
    leak, truth = make_leak("single", bank, papers)
    r = tracer.trace(leak)
    if r["suspects"] and r["suspects"][0]["centre"] == truth:
        ok += 1
print(f"1. One paper leaked (edits + decoys): found {ok}/{TRIALS}")

found = 0
for _ in range(TRIALS):
    leak, truth = make_leak("mixed", bank, papers)
    r = tracer.trace(leak)
    names = {s["centre"] for s in r["suspects"]}
    found += len(names & set(truth))
print(f"2. Mix of 3 papers: found {found} of {3 * TRIALS} true source centres")

ok = 0
for _ in range(TRIALS):
    leak, truth = make_leak("setter", bank, papers)
    r = tracer.trace(leak)
    if r["setter"] and r["setter"]["setter"] == truth and r["verdict"].startswith("Likely setter"):
        ok += 1
print(f"3. Setter memory leak: setter identified {ok}/{TRIALS}")

ok = 0
for _ in range(TRIALS):
    leak, truth = make_leak("fake", bank, papers)
    r = tracer.trace(leak)
    if not r["suspects"]:
        ok += 1
print(f"4. Fabricated leak: correctly refused to blame anyone {ok}/{TRIALS}")

print("\nExample report for one leaked paper:")
leak, truth = make_leak("single", bank, papers)
r = tracer.trace(leak)
print("True source:", truth)
print("Verdict:", r["verdict"])
print("Matched", r["matched"], "of", r["leaked_total"], "| unmatched:", r["unmatched_pct"], "%")
'''

for name, code in files.items():
    with open(name, "w", encoding="utf-8") as f:
        f.write(code)
    print("Created", name)

print("Done. All files created.")
