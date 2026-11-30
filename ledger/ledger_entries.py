import json
from pathlib import Path

from arc import MerkleTree, canonical_json

DEFAULT_LEDGER_DIRECTORY = Path(__file__).resolve().parent
ENTRIES_FILE_NAME = "entries.jsonl"
PUBLIC_KEY_FILE_NAME = "public_key.hex"
HEAD_FILE_NAME = "head.json"


def load_entries(ledger_directory: Path) -> list[dict]:
    entry_lines = (ledger_directory / ENTRIES_FILE_NAME).read_text(encoding="utf-8").splitlines()
    return [json.loads(entry_line) for entry_line in entry_lines if "" != entry_line.strip()]


def build_signed_payload(sequence: int, login: str, signed_at: str) -> bytes:
    return canonical_json(
        {"action": "sign_profile_ledger", "login": login, "sequence": sequence, "signed_at": signed_at}
    )


def build_merkle_tree(entries: list[dict]) -> MerkleTree:
    merkle_tree = MerkleTree()
    for entry in entries:
        merkle_tree.append(entry["content_hash"])
    return merkle_tree
