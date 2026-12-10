import time
import random
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from vault import setup_exam
from release import make_credentials, release_all, centre_open

NUM = 500

papers = {}
for c in range(1, NUM + 1):
    text = "\n".join(f"Q{i}: sample question {i} for centre {c}" for i in range(1, 91))
    papers[c] = text.encode()

start = time.time()
encrypted_papers, vault, shares, service = setup_exam(papers, time.time() + 2)
registry = make_credentials(papers.keys())
signing_key = Ed25519PrivateKey.generate()
public_key = signing_key.public_key()
print("Setup done in", round(time.time() - start, 2), "seconds")

offline = set(random.sample(range(1, NUM + 1), 100))
print("Offline centres:", len(offline))

time.sleep(3)

start = time.time()
messages = release_all(shares[:3], service, vault, registry, dict(registry), signing_key)
print("Release done in", round(time.time() - start, 2), "seconds")
print("Messages made:", len(messages))

biggest = max(len(m) for m in messages.values())
print("Biggest message:", biggest, "bytes", "(OK, under 200)" if biggest <= 200 else "(BAD)")
too_big = [c for c in offline if len(messages[c]) > 200]
print("Offline messages over 200 bytes:", len(too_big))

ok_online = 0
ok_offline = 0
for cid in range(1, NUM + 1):
    result = centre_open(messages[cid], registry[cid], public_key, encrypted_papers[cid])
    if result == papers[cid]:
        if cid in offline:
            ok_offline += 1
        else:
            ok_online += 1

print("Online centres that opened their paper:", ok_online, "of", NUM - len(offline))
print("Offline centres that opened their paper:", ok_offline, "of", len(offline))
print("ALL 500 WORK" if ok_online + ok_offline == NUM else "SOME FAILED")
