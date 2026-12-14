# Offline version: original SKU cost extraction and local reports only.
import argparse
from pathlib import Path
import pandas as pd
import re

parser = argparse.ArgumentParser()
parser.add_argument('source')
args = parser.parse_args()
def extract_cost(sku):
    try:
        if sku[:4] == "amzn":
            pattern = r'(\d{1,2}\.\d{1,2})[Pp]' # this is the RegEx to get the cost out of the amazon refurbished products
        else:
            pattern = r'([\d.]+)[Pp]' #this is the RegEx to get the cost out of the normal products
        match = re.search(pattern, sku)
        if match:
            return round(float(match.group(1)) / 1.2, 2)
        else:
            return ""
    except:
        return ""
df = pd.read_excel(args.source)
df = df[df['Cost'].isnull() | (df['Cost'] == '')]
df = df[df['CostPeriodStartDate'].isnull() | (df['CostPeriodStartDate'] == '')]
df = df.dropna(subset=['SKU'])

# adjust the cells
df['Hide'] = 'NO'
df['VAT'] = 20.0
df['VAT_DE_2020'] = 20.0
df['ShippingCostPerOrder'] = ""
df['SurchargeForShippingAbroad'] = ""
df['Value_of_unsellable_returns'] = ""
df['VAT_CATEGORY'] = "A_GEN_STANDARD"
df['Cost'] = df['SKU'].apply(lambda x: extract_cost(x) if pd.notnull(x) else "")

#define the errors dataframe
erros_df = df[df['Cost'] == '']
df = df[df['Cost'].notna() & df['Cost'].ne('')].copy()

workings_path = Path('Sellerboard_Workings.xlsx')
errors_path = Path('Sellerboard_Errors.xlsx')
#saving the data in the workings file
df.to_excel(workings_path, index=False)
erros_df.to_excel(errors_path, index=False)
