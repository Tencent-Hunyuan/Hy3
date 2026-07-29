import unittest

from src.stats import mean


class MeanTests(unittest.TestCase):
    def test_fractional_mean(self) -> None:
        self.assertEqual(mean([2, 3]), 2.5)

    def test_empty_values_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "must not be empty"):
            mean([])


if __name__ == "__main__":
    unittest.main()
