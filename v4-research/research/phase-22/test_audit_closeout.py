import unittest

from audit_closeout import audit


class CloseoutAuditTests(unittest.TestCase):
    def test_repository_closeout_invariants(self):
        result = audit()
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["indexed_experimental_phases"], 20)
        self.assertEqual(result["bounded_claims"], 10)
        self.assertEqual(result["broken_internal_links"], 0)
        self.assertEqual(result["publication_authorization"], "not granted by repository CI")


if __name__ == "__main__":
    unittest.main()
