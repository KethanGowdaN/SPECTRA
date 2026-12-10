import os
import hmac
import hashlib
from crypto_core import encrypt, decrypt
from vault import open_vault


def make_credentials(centre_ids):
    return {cid: os.urandom(16) for cid in centre_ids}


def cred_key(credential):
    return hashlib.sha256(b"centre-cred" + credential).digest()[:16]


def make_release_message(centre_id, credential, paper_key, signing_key):
    cid = centre_id.to_bytes(2, "big")
    wrapped = encrypt(cred_key(credential), paper_key, aad=cid)
    body = cid + wrapped
    signature = signing_key.sign(body)
    return body + signature


def release_all(given_shares, service, vault, registry, presented, signing_key, now=None):
    keys = open_vault(given_shares, service, vault, now)
    messages = {}
    for cid, cred in presented.items():
        real = registry.get(cid)
        if real is None or not hmac.compare_digest(real, cred):
            continue
        paper_key = bytes.fromhex(keys[str(cid)])
        messages[cid] = make_release_message(cid, cred, paper_key, signing_key)
    return messages


def centre_open(message, credential, public_key, encrypted_paper):
    body, signature = message[:-64], message[-64:]
    public_key.verify(signature, body)
    cid = body[:2]
    paper_key = decrypt(cred_key(credential), body[2:], aad=cid)
    centre_id = str(int.from_bytes(cid, "big")).encode()
    return decrypt(paper_key, encrypted_paper, aad=centre_id)
