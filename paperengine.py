import argparse, csv, json, os, random, statistics
from collections import Counter, defaultdict
from itertools import combinations

N_TOPICS, PER_TOPIC_BANK = 10, 300
N_SETTERS, PER_SETTER = 40, 75
PER_TOPIC_PAPER, MAX_PER_SETTER = 9, 6
LEVELS = [1, 2, 3, 4, 5]
TOPICS = [f"T{t:02d}" for t in range(1, N_TOPICS + 1)]


# ---------------- H0-2: dummy bank ----------------
def build_bank(rng):
    n = N_TOPICS * PER_TOPIC_BANK
    setters = [f"S{s:02d}" for s in range(1, N_SETTERS + 1) for _ in range(PER_SETTER)]
    rng.shuffle(setters)
    bank = []
    for t, topic in enumerate(TOPICS):
        diffs = [LEVELS[i % 5] for i in range(PER_TOPIC_BANK)]  # 60 of each level
        rng.shuffle(diffs)
        for k in range(PER_TOPIC_BANK):
            i = t * PER_TOPIC_BANK + k
            d = diffs[k]
            bank.append({
                "qid": f"Q{i+1:04d}", "topic": topic, "setter": setters[i], "difficulty": d,
                # dummy template: base numbers scale with difficulty
                "a": rng.randint(10 * d, 50 * d), "b": rng.randint(2, 9 * d),
            })
    assert len(bank) == n
    return bank


def render(q, rng):
    """Micro-variation: nudge the numbers, recompute answer, build + shuffle options."""
    a = q["a"] + rng.randint(-3, 3)
    b = max(1, q["b"] + rng.randint(-1, 1))
    ans = a * b
    distractors = {ans + b, ans - b, ans + a, a + b} - {ans}
    opts = [ans] + rng.sample(sorted(distractors), 3)
    rng.shuffle(opts)
    return {"text": f"[{q['topic']}] Compute {a} x {b}.", "a": a, "b": b,
            "options": opts, "key": "ABCD"[opts.index(ans)]}


# ---------------- H2-7: generator ----------------
def topic_quota(t_index):
    """9 per topic: 2 of each level, except one level gets 1. Rotating the short
    level across topics gives exactly 18 per level over the 90-question paper."""
    short = LEVELS[t_index % 5]
    return {lv: (1 if lv == short else 2) for lv in LEVELS}


def generate_paper(pool, usage, rng, tries=50):
    for _ in range(tries):
        picked, setter_ct = [], Counter()
        ok = True
        for t, topic in enumerate(TOPICS):
            for lv, need in topic_quota(t).items():
                for _ in range(need):  # one at a time so the setter cap is re-checked
                    cands = [q for q in pool[(topic, lv)]
                             if setter_ct[q["setter"]] < MAX_PER_SETTER and q not in picked]
                    if not cands:
                        ok = False; break
                    # least-used first (spreads reuse -> lowers overlap), random tie-break
                    low = min(usage[q["qid"]] for q in cands)
                    q = rng.choice([c for c in cands if usage[c["qid"]] == low])
                    picked.append(q); setter_ct[q["setter"]] += 1
                if not ok:
                    break
            if not ok:
                break
        if ok:
            for q in picked:
                usage[q["qid"]] += 1
            return picked
    raise RuntimeError("Could not satisfy constraints")


def generate_papers(bank, n_papers, seed):
    rng = random.Random(seed)
    pool = defaultdict(list)
    for q in bank:
        pool[(q["topic"], q["difficulty"])].append(q)
    usage = Counter()
    papers = []
    for p in range(n_papers):
        centre = f"C{p+1:03d}"
        crng = random.Random(f"{seed}-{centre}")       # reproducible per centre
        qs = generate_paper(pool, usage, rng)
        crng.shuffle(qs)                                # per-centre order shuffle
        items = []
        for pos, q in enumerate(qs, 1):
            r = render(q, crng)
            items.append({"pos": pos, "qid": q["qid"], "topic": q["topic"],
                          "setter": q["setter"], "difficulty": q["difficulty"], **r})
        papers.append({"paper_id": f"P{p+1:03d}", "centre": centre, "items": items})
    return papers, usage


# ---------------- H7-9: validator + overlap ----------------
def validate(papers, bank):
    by_id = {q["qid"]: q for q in bank}
    errors = []
    for p in papers:
        it, pid = p["items"], p["paper_id"]
        qids = [i["qid"] for i in it]
        if len(it) != N_TOPICS * PER_TOPIC_PAPER:
            errors.append(f"{pid}: {len(it)} questions")
        if len(set(qids)) != len(qids):
            errors.append(f"{pid}: duplicate question")
        for topic, c in Counter(i["topic"] for i in it).items():
            if c != PER_TOPIC_PAPER:
                errors.append(f"{pid}: {topic} has {c}")
        for s, c in Counter(i["setter"] for i in it).items():
            if c > MAX_PER_SETTER:
                errors.append(f"{pid}: setter {s} has {c}")
        dc = Counter(i["difficulty"] for i in it)
        if any(dc[lv] != len(it) // 5 for lv in LEVELS):
            errors.append(f"{pid}: difficulty {dict(dc)}")
        for i in it:
            src = by_id[i["qid"]]
            if (i["topic"], i["setter"], i["difficulty"]) != (src["topic"], src["setter"], src["difficulty"]):
                errors.append(f"{pid}: {i['qid']} metadata mismatch")
            if i["options"]["ABCD".index(i["key"])] != i["a"] * i["b"] or len(set(i["options"])) != 4:
                errors.append(f"{pid}: {i['qid']} bad key/options")
            if [x["pos"] for x in it] != list(range(1, len(it) + 1)):
                errors.append(f"{pid}: positions not sequential"); break
    return errors


def overlap_report(papers, usage, bank, out):
    sets = [(p["paper_id"], {i["qid"] for i in p["items"]}) for p in papers]
    rows, ov = [], []
    for (a, sa), (b, sb) in combinations(sets, 2):
        n = len(sa & sb); ov.append(n); rows.append((a, b, n))
    rows.sort(key=lambda r: -r[2])
    with open(os.path.join(out, "overlap_pairs_top100.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["paper_a", "paper_b", "shared_questions"]); w.writerows(rows[:100])
    used = [usage[q["qid"]] for q in bank]
    hist = Counter(ov)
    lines = [
        f"Papers: {len(papers)}   Pairs: {len(ov)}",
        f"Pairwise overlap  min={min(ov)}  mean={statistics.mean(ov):.2f}  max={max(ov)}",
        "Overlap histogram (shared Qs: pairs): " + ", ".join(f"{k}:{hist[k]}" for k in sorted(hist)),
        f"Question usage  min={min(used)}  mean={statistics.mean(used):.2f}  max={max(used)}  unused={used.count(0)}",
    ]
    return lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--papers", type=int, default=500)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="out")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    bank = build_bank(random.Random(args.seed))
    with open(os.path.join(args.out, "bank.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=bank[0].keys()); w.writeheader(); w.writerows(bank)

    papers, usage = generate_papers(bank, args.papers, args.seed)
    with open(os.path.join(args.out, "papers.json"), "w") as f:
        json.dump(papers, f)

    errors = validate(papers, bank)
    lines = [f"Validation: {'PASS' if not errors else 'FAIL'} ({len(errors)} errors)"] + errors[:50]
    lines += overlap_report(papers, usage, bank, args.out)
    with open(os.path.join(args.out, "report.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

