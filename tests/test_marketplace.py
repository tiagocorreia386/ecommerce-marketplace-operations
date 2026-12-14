"""Regression checks for pricing joins, strategy selection and SKU costs."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from demo import ROOT, make_inputs, run_repricing
from listing_preview import prepare_purchase


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        make_inputs(self.folder)

    def test_strategy_and_break_even(self):
        result = run_repricing(self.folder)
        self.assertEqual(result.StrategyID.tolist(), [501, 504, 505, 506, 501])
        self.assertEqual(result.BuyPrice.tolist(), [5, 40, 5, 5, 5])
        self.assertTrue((result.MaxPrice >= result.MinPrice).all())
        expected = round((round(5 / 1.2, 2) + 2 + .4 + .4) / (1 / 1.2 - .12), 2)
        self.assertEqual(result.loc[0, 'BreakEvenPrice'], expected)

    def test_duplicate_market_asin_does_not_shift_prices(self):
        baseline = run_repricing(self.folder)
        path = self.folder / 'market.xlsx'
        market = pd.read_excel(path)
        pd.concat([market.iloc[:1], market], ignore_index=True).to_excel(path, index=False)
        result = run_repricing(self.folder)
        pd.testing.assert_frame_equal(result, baseline)

    def test_duplicate_inventory_sku_rejected(self):
        path = self.folder / 'inventory.xlsx'
        stock = pd.read_excel(path)
        pd.concat([stock, stock.iloc[:1]], ignore_index=True).to_excel(path, index=False)
        with self.assertRaises(subprocess.CalledProcessError):
            run_repricing(self.folder)
        self.assertFalse((self.folder / 'repricing.csv').exists())

    def test_listing_preview(self):
        purchase = pd.DataFrame({'EAN': ['000001', None], 'CoG': [4.25, 8.0], 'Break Even': [10.10, 20.0]})
        result = prepare_purchase(purchase, 'Example')
        self.assertEqual(len(result), 1)
        self.assertTrue(result.iloc[0]['SKU'].endswith('-4.25p'))
        self.assertEqual(result.iloc[0]['Price'], 14.99)

    def test_invalid_sku_only_in_error_report(self):
        pd.DataFrame({
            'SKU': ['DEMO-12.00P', 'DEMO-BAD', 'DEMO-25.00P'],
            'Cost': [None, None, 5.0], 'CostPeriodStartDate': [None, None, None],
        }).to_excel(self.folder / 'products.xlsx', index=False)
        subprocess.run([sys.executable, str(ROOT / 'prepare_cost_updates.py'), 'products.xlsx'],
                       cwd=self.folder, check=True, timeout=60)
        result = pd.read_excel(self.folder / 'Sellerboard_Workings.xlsx')
        errors = pd.read_excel(self.folder / 'Sellerboard_Errors.xlsx')
        self.assertEqual(result['SKU'].tolist(), ['DEMO-12.00P'])
        self.assertEqual(result['Cost'].tolist(), [10])
        self.assertEqual(errors['SKU'].tolist(), ['DEMO-BAD'])


if __name__ == '__main__':
    unittest.main()
