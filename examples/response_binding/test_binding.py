import sqlite3
import unittest

import binding


A = "example-instance-a"
B = "example-instance-b"


def series(instance, *points):
    return {
        "dimensions": {} if instance is None else {"resourceId": instance},
        "name": "CpuUtilization",
        "namespace": "oci_computeagent",
        "aggregated-datapoints": [
            {"timestamp": ts, "value": value} for ts, value in points
        ],
    }


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.execute(
            "CREATE TABLE observations ("
            "instance TEXT NOT NULL, ts TEXT NOT NULL, value REAL NOT NULL, "
            "PRIMARY KEY (instance, ts))"
        )

    def ingest(self, requested, *entries):
        binding.ingest(self.db, requested, {"data": list(entries)})

    def rows(self):
        return self.db.execute(
            "SELECT instance, ts, value FROM observations ORDER BY instance, ts"
        ).fetchall()

    def test_zero_and_distinct_values_at_same_timestamp(self):
        self.ingest(A, series(A, ("t1", 0)))
        self.ingest(B, series(B, ("t1", 7.5)))
        self.assertEqual(self.rows(), [(A, "t1", 0), (B, "t1", 7.5)])

    def test_late_mismatched_or_missing_id_rejects_entire_batch(self):
        for instance in (B, None):
            for points in ((), (("t2", 2),)):
                with self.subTest(instance=instance, points=points):
                    with self.assertRaisesRegex(ValueError, "resourceId"):
                        self.ingest(A, series(A, ("t1", 1)), series(instance, *points))
                    self.assertEqual(self.rows(), [])

    def test_duplicate_primary_key_rolls_back_batch(self):
        self.ingest(A, series(A, ("t1", 3)))
        with self.assertRaises(sqlite3.IntegrityError):
            self.ingest(A, series(A, ("t2", 4), ("t1", 5)))
        self.assertFalse(self.db.in_transaction)
        self.assertEqual(self.rows(), [(A, "t1", 3)])


if __name__ == "__main__":
    unittest.main()