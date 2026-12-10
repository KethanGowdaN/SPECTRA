import os
import json
import hashlib
from Crypto.Protocol.SecretSharing import Shamir
from crypto_core import encrypt, decrypt
from time_service import TimeService


def make_vault_key(secret, token):
    # mix the trustee secret and the time token into one key
    return hashlib.sha256(secret + token).digest()[:16]


def setup_exam(papers, release_at):
    # Lock 1: trustees
    S = os.urandom(16)
    shares = Shamir.split(3, 5, S)

    # Lock 2: time
    service = TimeService(release_at)

    # Lock each paper with its own key
    paper_keys = {}
    encrypted_papers = {}
    for centre_id, paper in papers.items():
        key = os.urandom(16)
        paper_keys[str(centre_id)] = key.hex()
        encrypted_papers[centre_id] = encrypt(key, paper, aad=str(centre_id).encode())

    # Put all paper keys into a vault locked by S + token
    vault_key = make_vault_key(S, service._token)
    vault = encrypt(vault_key, json.dumps(paper_keys).encode())

    return encrypted_papers, vault, shares, service


def open_vault(given_shares, service, vault, now=None):
    if len(given_shares) < 3:
        raise PermissionError("Need at least 3 trustees")
    token = service.token(now)          # fails if too early
    S = Shamir.combine(given_shares)
    vault_key = make_vault_key(S, token)
    return json.loads(decrypt(vault_key, vault))
