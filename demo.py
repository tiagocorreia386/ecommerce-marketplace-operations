"""Reprice fictional marketplace products using local exports."""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent


def make_inputs(folder):
    products = [
        ('A-5.00p', 'Regular', 5),
        ('B-40.00p', 'Regular', 40),
        ('C-fbm-5.00p', 'Regular', 5),
        ('D-5.00p', 'Regular', 5),
        ('E-5.00p', 'Example Brand', 5),
    ]
    pricing = []
    market = []
    inventory = []
    for i, (sku, title, cost) in enumerate(products):
        asin = f'EXAMPLE{i}'
        price = 90 if i == 1 else 22
        pricing.append({
            'ASIN': asin, 'SKU': sku, 'Title': title, 'BuyPrice': cost,
            'BreakEvenPrice': cost + 5, 'MinPrice': cost + 7, 'MaxPrice': price,
        })
        market.append({
            'ASIN': asin, 'Title': 'Product', 'Amazon: Current': 0,
            'Lowest FBA Seller': 'Other seller', 'FBA Pick&Pack Fee': 2.0,
            'Count of retrieved live offers: New, FBA': 2,
            'Count of retrieved live offers: New, FBM': 1,
            'Buy Box: Current': price, 'Buy Box: 30 days avg.': price - 1,
            'Buy Box: 90 days avg.': price - 2, 'Buy Box: 180 days avg.': price - 3,
            'Buy Box: Highest': price + 3, 'Buy Box Seller': 'Seller',
            'Buy Box: Is FBA': True, 'Categories: Root': 'Example', 'Package: Weight (g)': 500,
        })
        inventory.append({
            'asin': asin, 'sku': sku, 'condition': 'Used' if i == 3 else 'New',
            'available': 4, 'estimated-excess-quantity': 0,
            'inv-age-0-to-30-days': 0 if i == 1 else 4,
            'inv-age-31-to-60-days': 0, 'inv-age-61-to-90-days': 0,
            'inv-age-91-to-180-days': 0, 'inv-age-181-to-270-days': 4 if i == 1 else 0,
            'inv-age-271-to-365-days': 0, 'inv-age-365-plus-days': 0,
        })
    for name, rows in [('pricing', pricing), ('market', market), ('inventory', inventory)]:
        pd.DataFrame(rows).to_excel(folder / f'{name}.xlsx', index=False)


def run_repricing(folder):
    subprocess.run([
        sys.executable, str(ROOT / 'repricing_preview.py'), 'pricing.xlsx', 'market.xlsx',
        'inventory.xlsx', str(ROOT / 'repricing.example.json'), 'repricing.csv',
    ], cwd=folder, check=True, timeout=60)
    return pd.read_csv(folder / 'repricing.csv')


def run(folder):
    make_inputs(folder)
    result = run_repricing(folder)
    print(result[['SKU', 'BuyPrice', 'BreakEvenPrice', 'MinPrice', 'MaxPrice', 'StrategyID']].to_string(index=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, help='Create a new folder for the fictional exports.')
    args = parser.parse_args()
    if args.output:
        args.output.mkdir(parents=True, exist_ok=False)
        run(args.output.resolve())
    else:
        with tempfile.TemporaryDirectory() as temp:
            run(Path(temp))
