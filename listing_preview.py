import argparse
import math
from datetime import datetime
import pandas as pd

def sku(row, store_name):
    index = row.name + 1
    today = datetime.today()
    SKU_date = "{:d}.{:d}.{:02d}".format(today.day, today.month, today.year % 100)
    CoG = "{:.2f}".format(row['CoG']).lstrip('0') 
    store_name_treated = store_name.lower().replace(" ", "")
    sku = f"{index}DEMO-{SKU_date}-STR:{store_name_treated}-{CoG}p"
    if row["EAN"]=="":
        return ""
    else:
        return sku

def calculate_price(row):
    price = row['CoG'] + row['Break Even']
    rounded_up_price = math.ceil(price) - 0.01
    return rounded_up_price


def prepare_purchase(df_purchase, store_name):
    if len(store_name) > 13:
        raise ValueError("Store name must be at most 13 characters")
    df_purchase = df_purchase.loc[:, ~df_purchase.columns.str.match('^Unnamed')]
    df_purchase = df_purchase.dropna(subset=["EAN"]).copy()
    df_purchase['SKU'] = df_purchase.apply(sku, axis=1, store_name=store_name)
    df_purchase['Price'] = df_purchase.apply(calculate_price, axis=1)
    return df_purchase


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Preview purchase SKUs and initial prices")
    parser.add_argument("source")
    parser.add_argument("store")
    parser.add_argument("output")
    args = parser.parse_args()
    prepare_purchase(pd.read_excel(args.source), args.store).to_excel(args.output, index=False)
