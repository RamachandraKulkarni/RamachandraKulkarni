import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ledger"))

from arc import ARCKeyPair, MerkleTree

import sign_ledger
import verify_ledger

SIGNED_AT = "2026-11-30T09:00:00Z"


class LedgerTest(unittest.TestCase):
    def setUp(self):
        temporary_directory = tempfile.TemporaryDirectory()
        self.addCleanup(temporary_directory.cleanup)
        self.ledger_directory = Path(temporary_directory.name)
        (self.ledger_directory / "entries.jsonl").write_text("")
        (self.ledger_directory / "head.json").write_text('{"leaf_count": 0, "root": null}\n')
        self.key_pair = ARCKeyPair.generate()

    def sign(self, login: str) -> dict:
        return sign_ledger.sign_ledger_for_login(self.ledger_directory, login, self.key_pair, SIGNED_AT)

    def rewrite_first_entry(self, **changed_fields) -> None:
        entries_path = self.ledger_directory / "entries.jsonl"
        entry_lines = entries_path.read_text().splitlines()
        entry_lines[0] = json.dumps({**json.loads(entry_lines[0]), **changed_fields})
        entries_path.write_text("\n".join(entry_lines) + "\n")

    def test_empty_ledger_is_valid_and_reported_as_empty(self):
        report_lines, is_ledger_valid = verify_ledger.verify_ledger(self.ledger_directory)
        self.assertTrue(is_ledger_valid)
        self.assertEqual(verify_ledger.EMPTY_VERDICT, report_lines[-1])

    def test_signed_ledger_verifies(self):
        for login in ("ada", "grace", "linus"):
            self.sign(login)
        report_lines, is_ledger_valid = verify_ledger.verify_ledger(self.ledger_directory)
        self.assertTrue(is_ledger_valid)
        self.assertIn("3 of 3 valid", report_lines[1])
        self.assertEqual(verify_ledger.VERIFIED_VERDICT, report_lines[-1])

    def test_reply_proof_verifies_against_the_reply_root(self):
        self.sign("ada")
        self.sign("grace")
        signing = self.sign("linus")
        self.assertTrue(
            MerkleTree.verify_inclusion(signing["entry"]["content_hash"], signing["inclusion_proof"], signing["root"])
        )

    def test_signing_twice_appends_once(self):
        first_signing = self.sign("ada")
        second_signing = self.sign("ada")
        self.assertTrue(first_signing["is_new_signature"])
        self.assertFalse(second_signing["is_new_signature"])
        self.assertEqual(1, len((self.ledger_directory / "entries.jsonl").read_text().splitlines()))

    def test_login_that_could_inject_markup_is_rejected(self):
        for rejected_login in ('a"><script>', "a b", "", "a" * 40):
            with self.assertRaises(ValueError, msg=rejected_login):
                self.sign(rejected_login)

    def test_changed_login_invalidates_the_ledger(self):
        self.sign("ada")
        self.rewrite_first_entry(login="mallory")
        self.assertFalse(verify_ledger.verify_ledger(self.ledger_directory)[1])

    def test_entry_signed_by_another_key_invalidates_the_ledger(self):
        self.sign("ada")
        forged_payload = sign_ledger.build_signed_payload(0, "ada", SIGNED_AT)
        self.rewrite_first_entry(signature=ARCKeyPair.generate().sign(forged_payload))
        self.assertFalse(verify_ledger.verify_ledger(self.ledger_directory)[1])

    def test_removed_entry_no_longer_matches_the_head(self):
        self.sign("ada")
        self.sign("grace")
        entries_path = self.ledger_directory / "entries.jsonl"
        entries_path.write_text(entries_path.read_text().splitlines()[0] + "\n")
        report_lines, is_ledger_valid = verify_ledger.verify_ledger(self.ledger_directory)
        self.assertFalse(is_ledger_valid)
        self.assertIn("DOES NOT MATCH", report_lines[3])


if "__main__" == __name__:
    unittest.main()
