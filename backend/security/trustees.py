import os
from Crypto.Protocol.SecretSharing import Shamir

# The secret that the trustees protect
secret = os.urandom(16)
print("Original secret:", secret.hex())

# Split it into 5 pieces. Any 3 pieces can rebuild it.
shares = Shamir.split(3, 5, secret)
print("Number of pieces:", len(shares))

# Test 1: 3 trustees together should work
rebuilt = Shamir.combine(shares[:3])
print("3 trustees rebuilt:", rebuilt.hex())
print("OK: 3 trustees work" if rebuilt == secret else "BAD")

# Test 2: a different group of 3 should also work
rebuilt2 = Shamir.combine([shares[0], shares[2], shares[4]])
print("OK: other 3 work" if rebuilt2 == secret else "BAD")

# Test 3: only 2 trustees should NOT work
wrong = Shamir.combine(shares[:2])
print("OK: 2 trustees fail" if wrong != secret else "BAD")
