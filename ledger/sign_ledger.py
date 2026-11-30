import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path

from arc import ARCKeyPair, sha256_hex

from ledger_entries import (
    DEFAULT_LEDGER_DIRECTORY,
    ENTRIES_FILE_NAME,
    HEAD_FILE_NAME,
    PUBLIC_KEY_FILE_NAME,
    build_merkle_tree,
    build_signed_payload,
    load_entries,
)

# The login comes from an issue event, so it is validated before it is signed or rendered.
GITHUB_LOGIN = re.compile(r"[A-Za-z0-9-]{1,39}")
ED25519_PRIVATE_KEY_HEX = re.compile(r"[0-9a-f]{64}")


def find_entry_for_login(entries: list[dict], login: str) -> dict | None:
    return next((entry for entry in entries if login == entry["login"]), None)


def append_signed_entry(ledger_directory: Path, entries: list[dict], login: str, key_pair: ARCKeyPair, signed_at: str) -> dict:
    signed_payload = build_signed_payload(len(entries), login, signed_at)
    entry = {
        "sequence": len(entries),
        "login": login,
        "signed_at": signed_at,
        "content_hash": sha256_hex(signed_payload),
        "signature": key_pair.sign(signed_payload),
    }
    with (ledger_directory / ENTRIES_FILE_NAME).open("a", encoding="utf-8") as entries_file:
        entries_file.write(json.dumps(entry) + "\n")
    (ledger_directory / PUBLIC_KEY_FILE_NAME).write_text(key_pair.public_key_hex + "\n", encoding="utf-8")
    return entry


def sign_ledger_for_login(ledger_directory: Path, login: str, key_pair: ARCKeyPair, signed_at: str) -> dict:
    if None is GITHUB_LOGIN.fullmatch(login):
        raise ValueError("login is not a valid GitHub login")
    entries = load_entries(ledger_directory)
    entry = find_entry_for_login(entries, login)
    is_new_signature = None is entry
    # One entry per login keeps the ledger bounded and makes repeat clicks harmless.
    if is_new_signature:
        entry = append_signed_entry(ledger_directory, entries, login, key_pair, signed_at)
        entries.append(entry)
    merkle_tree = build_merkle_tree(entries)
    head = {"leaf_count": len(entries), "root": merkle_tree.root()}
    (ledger_directory / HEAD_FILE_NAME).write_text(json.dumps(head) + "\n", encoding="utf-8")
    return {
        "entry": entry,
        "is_new_signature": is_new_signature,
        "inclusion_proof": merkle_tree.prove(entry["sequence"]),
        "root": head["root"],
    }


def render_issue_reply(signing: dict) -> str:
    entry = signing["entry"]
    opening = "Signed." if signing["is_new_signature"] else "You had already signed, so nothing was appended."
    return (
        f"{opening} You are entry #{entry['sequence']} in the ledger.\n\n"
        "Verify your inclusion proof with `pip install arc-protocol`:\n\n"
        "```python\n"
        "from arc import MerkleTree\n\n"
        f"content_hash = \"{entry['content_hash']}\"\n"
        f"inclusion_proof = {json.dumps(signing['inclusion_proof'])}\n"
        f"root = \"{signing['root']}\"\n"
        "print(MerkleTree.verify_inclusion(content_hash, inclusion_proof, root))\n"
        "```\n\n"
        "The root is the ledger head at the time of this reply. It changes as the ledger grows."
    )


def main() -> None:
    private_key_hex = os.environ.get("ARC_SIGNING_KEY_HEX", "")
    signer_login = os.environ.get("SIGNER_LOGIN", "")
    if "" == private_key_hex:
        print("The ledger signing key is not configured yet, so nothing was signed.")
        return
    if None is ED25519_PRIVATE_KEY_HEX.fullmatch(private_key_hex):
        raise SystemExit("ARC_SIGNING_KEY_HEX must be 64 lowercase hex characters")
    if None is GITHUB_LOGIN.fullmatch(signer_login):
        print("That GitHub login cannot be signed into the ledger.")
        return
    signed_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    signing = sign_ledger_for_login(
        DEFAULT_LEDGER_DIRECTORY, signer_login, ARCKeyPair.from_private_key_hex(private_key_hex), signed_at
    )
    print(render_issue_reply(signing))


if "__main__" == __name__:
    main()
