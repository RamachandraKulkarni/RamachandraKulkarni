import json
import sys
from pathlib import Path

from arc import sha256_hex
from arc.signing import verify_with_public_key_hex

from ledger_entries import (
    DEFAULT_LEDGER_DIRECTORY,
    HEAD_FILE_NAME,
    PUBLIC_KEY_FILE_NAME,
    build_merkle_tree,
    build_signed_payload,
    load_entries,
)

VERIFIED_VERDICT = "ledger verified"
EMPTY_VERDICT = "ledger is empty: be the first to sign it"
INVALID_VERDICT = "ledger INVALID"


def is_entry_authentic(entry: dict, expected_sequence: int, public_key_hex: str) -> bool:
    signed_payload = build_signed_payload(entry["sequence"], entry["login"], entry["signed_at"])
    return (
        expected_sequence == entry["sequence"]
        and sha256_hex(signed_payload) == entry["content_hash"]
        and verify_with_public_key_hex(signed_payload, entry["signature"], public_key_hex)
    )


def verify_ledger(ledger_directory: Path) -> tuple[list[str], bool]:
    entries = load_entries(ledger_directory)
    head = json.loads((ledger_directory / HEAD_FILE_NAME).read_text(encoding="utf-8"))
    if 0 == len(entries):
        is_head_empty = 0 == head["leaf_count"] and None is head["root"]
        return ["entries      0", EMPTY_VERDICT if is_head_empty else INVALID_VERDICT], is_head_empty
    public_key_hex = (ledger_directory / PUBLIC_KEY_FILE_NAME).read_text(encoding="utf-8").strip()
    authentic_entry_count = sum(
        1 for sequence, entry in enumerate(entries) if is_entry_authentic(entry, sequence, public_key_hex)
    )
    merkle_root = build_merkle_tree(entries).root()
    does_head_match = len(entries) == head["leaf_count"] and merkle_root == head["root"]
    is_ledger_valid = len(entries) == authentic_entry_count and does_head_match
    latest_entry = entries[-1]
    report_lines = [
        f"entries      {len(entries)}",
        f"signatures   {authentic_entry_count} of {len(entries)} valid (ed25519 key {public_key_hex[:16]})",
        f"merkle root  {merkle_root}",
        f"head         {'matches' if does_head_match else 'DOES NOT MATCH'} ledger/head.json",
        f"latest       #{latest_entry['sequence']} {latest_entry['login']} {latest_entry['signed_at']}",
        VERIFIED_VERDICT if is_ledger_valid else INVALID_VERDICT,
    ]
    return report_lines, is_ledger_valid


def main() -> None:
    report_lines, is_ledger_valid = verify_ledger(DEFAULT_LEDGER_DIRECTORY)
    print("\n".join(report_lines))
    sys.exit(0 if is_ledger_valid else 1)


if "__main__" == __name__:
    main()
