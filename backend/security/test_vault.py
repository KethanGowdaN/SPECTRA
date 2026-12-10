import time
from vault import setup_exam, open_vault
from crypto_core import decrypt

papers = {
    1: b"Paper for centre 1",
    2: b"Paper for centre 2",
    3: b"Paper for centre 3",
}

encrypted_papers, vault, shares, service = setup_exam(papers, time.time() + 3)

try:
    open_vault(shares[:2], service, vault)
    print("BAD: 2 trustees opened it")
except PermissionError as e:
    print("OK:", e)

try:
    open_vault(shares[:3], service, vault)
    print("BAD: opened before T")
except PermissionError as e:
    print("OK:", e)

print("Waiting 4 seconds...")
time.sleep(4)

keys = open_vault(shares[:3], service, vault)
key2 = bytes.fromhex(keys["2"])
print("OK: centre 2 paper =", decrypt(key2, encrypted_papers[2], aad=b"2"))

keys = open_vault([shares[1], shares[3], shares[4]], service, vault)
print("OK: other 3 trustees also work")
