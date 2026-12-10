import random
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
