import os
from crypto_core import encrypt, decrypt

key = os.urandom(16)
locked = encrypt(key, b"Q1: What is 2+2?")
print("Unlocked:", decrypt(key, locked))

try:
    decrypt(os.urandom(16), locked)
    print("BAD")
except Exception:
    print("OK: wrong key failed")
