import os
import time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from vault import setup_exam
from release import make_credentials, release_all, centre_open

papers = {
    1: b"Paper for centre 1",
    2: b"Paper for centre 2",
    3: b"Paper for centre 3",
}

encrypted_papers, vault, shares, service = setup_exam(papers, time.time() + 3)
registry = make_credentials(papers.keys())
signing_key = Ed25519PrivateKey.generate()
public_key = signing_key.public_key()

presented = {1: registry[1], 2: registry[2], 3: os.urandom(16)}

try:
    release_all(shares[:3], service, vault, registry, presented, signing_key)
    print("BAD: released too early")
except PermissionError:
    print("OK: too early")

print("Waiting 4 seconds...")
time.sleep(4)

messages = release_all(shares[:3], service, vault, registry, presented, signing_key)
print("Centres that got a message:", sorted(messages))
print("OK: centre 3 (fake credential) got nothing" if 3 not in messages else "BAD")

size = len(messages[1])
print("Message size:", size, "bytes", "(under 200)" if size <= 200 else "BAD: too big")

print("Centre 1 paper:", centre_open(messages[1], registry[1], public_key, encrypted_papers[1]))

try:
    centre_open(messages[1], registry[2], public_key, encrypted_papers[1])
    print("BAD: wrong credential worked")
except Exception:
    print("OK: wrong credential failed")

bad = bytearray(messages[1])
bad[5] ^= 1
try:
    centre_open(bytes(bad), registry[1], public_key, encrypted_papers[1])
    print("BAD: changed message accepted")
except Exception:
    print("OK: tampered message rejected")
