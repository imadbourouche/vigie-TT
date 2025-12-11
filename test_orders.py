import unittest
from datetime import datetime, timezone
from solution import parse_orders, validate_and_aggregate

class TestOrders(unittest.TestCase):

    def test_parse_orders_valid(self):
        lines = [
            '{"id": "o1", "marketplace": "amazon", "amount_cents": 1000}',
            '{"id": "o2", "marketplace": "", "amount_cents": -200}'
        ]
        orders = parse_orders(lines)
        self.assertEqual(len(orders), 2)
        self.assertEqual(orders[0]["id"], "o1")
        self.assertEqual(orders[1]["amount_cents"], -200)

    def test_validate_and_aggregate_suspicious_and_revenue(self):
        orders = [
            {"id": "o1", "marketplace": "amazon", "amount_cents": 2599},
            {"id": "o2", "marketplace": "cdiscount", "amount_cents": 1299},
            {"id": "o3", "marketplace": "amazon", "amount_cents": -500},
            {"id": "o4", "marketplace": "", "amount_cents": 5000},
        ]
        total, mp_rev, suspicious = validate_and_aggregate(orders)

        # o3 excluded (negative), o4 included in total but not in marketplace
        # Total = 2599 + 1299 = 3898 cents = 38.98 EUR
        self.assertAlmostEqual(total, 38.98)
        self.assertAlmostEqual(mp_rev["amazon"], 25.99)
        self.assertAlmostEqual(mp_rev["cdiscount"], 12.99)
        self.assertEqual(len(mp_rev), 2)
        self.assertIn("- o3: negative amount (-500)", suspicious)
        self.assertIn("- o4: empty marketplace", suspicious)

    def test_validate_and_aggregate_with_date_filter(self):
        orders = [
            {"id": "o1", "marketplace": "amazon", "amount_cents": 1000, "created_at": "2024-11-01T10:00:00Z"},
            {"id": "o2", "marketplace": "amazon", "amount_cents": 2000, "created_at": "2024-10-31T23:59:59Z"},
            {"id": "o3", "marketplace": "amazon", "amount_cents": 3000, "created_at": "2024-11-02T10:00:00Z"},
        ]
        
        from_date = datetime(2024, 11, 1, tzinfo=timezone.utc)
        total, mp_rev, suspicious = validate_and_aggregate(orders, from_date=from_date)
        
        # o2 is before cutoff → excluded
        self.assertAlmostEqual(total, 40.00)  # 1000 + 3000 = 4000 cents
        self.assertAlmostEqual(mp_rev["amazon"], 40.00)

    # ✅ BONUS TESTS: critical edge cases per spec & README
    def test_amount_negative_zero(self):
        """
        Test -0 (which is int in Python, and == 0) → NOT suspicious, included in revenue.
        """
        orders = [
            {"id": "o1", "marketplace": "amazon", "amount_cents": -0}
        ]
        total, mp_rev, suspicious = validate_and_aggregate(orders)

        # -0 is int and >= 0 → valid
        self.assertEqual(total, 0.00)
        self.assertEqual(mp_rev["amazon"], 0.00)
        self.assertEqual(suspicious, [])  # NOT suspicious

    def test_amount_float_negative_50_point_0(self):
        """
        Test -50.0 → suspicious for *both* negative and invalid type (but we report type first).
        Still excluded from revenue.
        """
        orders = [
            {"id": "o3", "marketplace": "amazon", "amount_cents": -50.0}
        ]
        total, mp_rev, suspicious = validate_and_aggregate(orders)

        self.assertEqual(total, 0.00)
        self.assertEqual(mp_rev, {})
        # Now that floats are allowed, this should be caught as negative check
        self.assertIn("- o3: negative amount (-50.0)", suspicious)

if __name__ == "__main__":
    unittest.main()