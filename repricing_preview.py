"""Offline historical repricing policy calculation; not for upload."""
import argparse
import json
import math
import re
import pandas as pd

parser = argparse.ArgumentParser(description="Prepare a local repricing preview")
parser.add_argument("pricing")
parser.add_argument("market")
parser.add_argument("inventory")
parser.add_argument("settings")
parser.add_argument("output")
args = parser.parse_args()
df_PPP_original = pd.read_excel(args.pricing)
df_keepa = pd.read_excel(args.market)
df_inventory = pd.read_excel(args.inventory)
with open(args.settings, encoding="utf-8") as f:
    settings = json.load(f)
minPrice_invAge_less_30days = settings['minPrice_invAge_less_30days']
minPrice_invAge_less_60days = settings['minPrice_invAge_less_60days']
minPrice_invAge_less_90days = settings['minPrice_invAge_less_90days']
minPrice_invAge_less_180days = settings['minPrice_invAge_less_180days']
minPrice_invAge_more_180days = settings['minPrice_invAge_more_180days']
strategyID_invAge_less_30days = settings['strategyID_invAge_less_30days']
strategyID_invAge_less_60days = settings['strategyID_invAge_less_60days']
strategyID_invAge_less_90days = settings['strategyID_invAge_less_90days']
strategyID_invAge_less_180days = settings['strategyID_invAge_less_180days']
strategyID_invAge_more_180days = settings['strategyID_invAge_more_180days']
strategyID_only_FBMsellers = settings['strategyID_only_FBMsellers']
strategyName_only_FBMsellers = settings['strategyName_only_FBMsellers']
prep_center_fee = settings['prep_center_fee']
shipping_fee_per_kg = settings['shipping_fee_per_kg']
FBA_referral_feee_percentage = settings['FBA_referral_feee_percentage']
VAT_percentage = settings['VAT_percentage']
strategyID_FBM_prodcuts = settings['strategyID_FBM_prodcuts']
strategyID_USED_prodcuts = settings['strategyID_USED_prodcuts']
maxPrice_percentage_currentPrice = settings['maxPrice_percentage_currentPrice']
maxPrice_percentage_30_days_average = settings['maxPrice_percentage_30_days_average']
maxPrice_percentage_more_30_days_average = settings['maxPrice_percentage_more_30_days_average']
price_reduction_if_no_buy_box = settings['price_reduction_if_no_buy_box']
maxPrice_max_ROI = settings['maxPrice_max_ROI']
maxPrice_min_profit = settings['maxPrice_min_profit']
maxPrice_invAge_more_180_days = settings['maxPrice_invAge_more_180_days']
maxPrice_invAge_91_180_days = settings['maxPrice_invAge_91_180_days']
minPrice_SpecialBrand_buyPrice_less10 = settings['minPrice_SpecialBrand_buyPrice_less10']
minPrice_SpecialBrand_buyPrice_less20 = settings['minPrice_SpecialBrand_buyPrice_less20']
minPrice_SpecialBrand_buyPrice_less30 = settings['minPrice_SpecialBrand_buyPrice_less30']
minPrice_SpecialBrand_buyPrice_less35 = settings['minPrice_SpecialBrand_buyPrice_less35']
minPrice_SpecialBrand_buyPrice_less40 = settings['minPrice_SpecialBrand_buyPrice_less40']
minPrice_SpecialBrand_buyPrice_less45 = settings['minPrice_SpecialBrand_buyPrice_less45']
minPrice_SpecialBrand_buyPrice_less55 = settings['minPrice_SpecialBrand_buyPrice_less55']
minPrice_SpecialBrand_buyPrice_more55 = settings['minPrice_SpecialBrand_buyPrice_more55']

# clean the ASIN and sku column in all files
df_keepa['ASIN'] = df_keepa['ASIN'].astype(str).str.strip()
df_keepa = df_keepa.drop_duplicates(subset='ASIN', keep='first')
df_PPP_original['ASIN'] = df_PPP_original['ASIN'].astype(str).str.strip()
df_PPP_original['SKU'] = df_PPP_original['SKU'].astype(str).str.strip()
df_inventory['ASIN'] = df_inventory['asin'].astype(str).str.strip()
df_inventory['SKU'] = df_inventory['sku'].astype(str).str.strip()

# change the namings of the title in the PPP and keepa files
df_keepa.rename(columns={'Title': 'Title Keepa'}, inplace=True)
df_PPP_original.rename(columns={'Title': 'Title PPP'}, inplace=True)

#grabbing the initial data
df_calcs = df_PPP_original

# delete possible emojis in the column names
def clean_column_name(text):
    # Step 1: Remove emojis (keep original structure)
    emoji_pattern = re.compile(
        "["  
        "\U0001F600-\U0001F64F"  # emoticons  
        "\U0001F300-\U0001F5FF"  # symbols & pictographs  
        "\U0001F680-\U0001F6FF"  # transport & map symbols  
        "\U0001F1E0-\U0001F1FF"  # flags  
        "\U00002700-\U000027BF"  # dingbats  
        "\U0001F900-\U0001F9FF"  # supplemental symbols  
        "\U0001FA70-\U0001FAFF"  # extended symbols  
        "\U00002600-\U000026FF"  # miscellaneous symbols  
        "]+",
        flags=re.UNICODE
    )
    text = emoji_pattern.sub('', text)

    # Step 2: Remove spaces before colons
    text = re.sub(r'\s+:', ':', text)

    return text.strip()

df_keepa.columns = [clean_column_name(col).strip() for col in df_keepa.columns]

#grabbing the data needed from Keepa
keepa_columns_to_merge = ['Title Keepa',"Amazon: Current", "Lowest FBA Seller", "FBA Pick&Pack Fee", "Count of retrieved live offers: New, FBA", 
                          "Count of retrieved live offers: New, FBM", "Buy Box: Current", "Buy Box: 30 days avg.", "Buy Box: 90 days avg.",
                          "Buy Box: 180 days avg.", "Buy Box: Highest", "Buy Box Seller", "Buy Box: Is FBA", "Categories: Root", "ASIN",
                          "Package: Weight (g)"]
df_calcs = pd.merge(df_calcs, df_keepa[keepa_columns_to_merge], on='ASIN', how='left', validate='many_to_one')

# calculate the plus 181 days inventory age in the inventory file
df_inventory["inv-age-181-plus-days"] = df_inventory["inv-age-181-to-270-days"] + df_inventory["inv-age-271-to-365-days"] + df_inventory["inv-age-365-plus-days"]

#grabbing the data needed from the inventory file
inventory_file_columns_to_merge = ["SKU", "condition", 'available', "estimated-excess-quantity", "inv-age-0-to-30-days", "inv-age-31-to-60-days", 
                                   "inv-age-61-to-90-days", "inv-age-91-to-180-days", "inv-age-181-plus-days"]
df_calcs = pd.merge(df_calcs, df_inventory[inventory_file_columns_to_merge], on="SKU", how='left', validate="many_to_one")

#take the price out of the SKU for the buy price
def extract_cost(row):
    try:
        sku = row["SKU"]
        if sku[:4] == "amzn":
            pattern = r'(\d{1,2}\.\d{1,2})[Pp]' # this is the RegEx to get the cost out of the amazon refurbished products
        else:
            pattern = r'([\d.]+)[Pp]' #this is the RegEx to get the cost out of the normal products
        match = re.search(pattern, sku)
        if match:
            return round(float(match.group(1)), 2)
        else:
            return row["BuyPrice"]
    except:
        return row["BuyPrice"]

df_calcs['New BuyPrice'] = df_calcs.apply(extract_cost, axis = 1)

# calculate the average FBA fees and the average package weigth
average_fba_fees = round(df_calcs["FBA Pick&Pack Fee"].dropna().mean(), 2)
average_package_weigth = round(df_calcs["Package: Weight (g)"].dropna().mean(), 2)

# calculate the break even price
def break_even_price(row):
    price_without_VAT = round(1 / (1 + VAT_percentage) * row['New BuyPrice'], 2)

    fba_fees = row["FBA Pick&Pack Fee"]
    if pd.isna(fba_fees):
        fba_fees = average_fba_fees

    shipping_fee = round(shipping_fee_per_kg * row["Package: Weight (g)"] / 1000, 2)
    if pd.isna(shipping_fee):
        shipping_fee = round(shipping_fee_per_kg * average_package_weigth / 1000, 2)     
    
    Numerator = price_without_VAT + fba_fees + shipping_fee + prep_center_fee
    Denominator = 1 / (1 + VAT_percentage) - FBA_referral_feee_percentage

    break_even_price = Numerator / Denominator
    if pd.isna(break_even_price):
        break_even_price = row['BreakEvenPrice']

    return round(break_even_price, 2)

df_calcs['New BreakEvenPrice'] = df_calcs.apply(break_even_price, axis = 1)

#defining the auxiliary for Max 1
def Aux_for_max_1(row):

    auxiliary_for_max = 0

    if row['Buy Box: Current'] != 0 and pd.notna(row['Buy Box: Current']):
        auxiliary_for_max = row['Buy Box: Current'] * (1 + maxPrice_percentage_currentPrice)

    elif row["Buy Box: 30 days avg."] != 0 and pd.notna(row["Buy Box: 30 days avg."]):
        auxiliary_for_max = row["Buy Box: 30 days avg."] * (1 + maxPrice_percentage_30_days_average)

    elif row["Buy Box: 90 days avg."] != 0 and pd.notna(row["Buy Box: 90 days avg."]):
        auxiliary_for_max = row["Buy Box: 90 days avg."] * (1 + maxPrice_percentage_more_30_days_average)

    elif row["Buy Box: 180 days avg."] != 0 and pd.notna(row["Buy Box: 180 days avg."]):
        auxiliary_for_max = row["Buy Box: 180 days avg."] * (1 + maxPrice_percentage_more_30_days_average)

    elif row["Buy Box: Highest"] != 0 and pd.notna(row["Buy Box: Highest"]):
        auxiliary_for_max = row["Buy Box: Highest"] * (1 + maxPrice_percentage_more_30_days_average)

    auxiliary_for_max = auxiliary_for_max
    max_price = row['New BreakEvenPrice'] + max(row['New BuyPrice'] * maxPrice_max_ROI, maxPrice_min_profit)

    if max_price != 0:
        auxiliary_for_max = min(auxiliary_for_max, max_price)

    if pd.isna(auxiliary_for_max):
        auxiliary_for_max = row["MaxPrice"]

    return math.ceil(auxiliary_for_max / 5) * 5 - 0.01

df_calcs['Auxiliary for Max 1'] = df_calcs.apply(Aux_for_max_1, axis=1)


# Defining the auxiliary for Max 2 - example brand
def Aux_for_max_2(row):

    special_brand_price = 0
    auxiliary_for_max = row['Auxiliary for Max 1']

    if settings["special_brand"].lower() in row["Title PPP"].lower():

        buy_price = row['New BuyPrice']

        if buy_price < 10:
            special_brand_price = minPrice_SpecialBrand_buyPrice_less10
        elif buy_price < 20:
            special_brand_price = minPrice_SpecialBrand_buyPrice_less20
        elif buy_price < 30:
            special_brand_price = minPrice_SpecialBrand_buyPrice_less30
        elif buy_price < 35:
            special_brand_price = minPrice_SpecialBrand_buyPrice_less35
        elif buy_price < 40:
            special_brand_price = minPrice_SpecialBrand_buyPrice_less40
        elif buy_price < 45:
            special_brand_price = minPrice_SpecialBrand_buyPrice_less45
        elif buy_price < 55:
            special_brand_price = minPrice_SpecialBrand_buyPrice_less55
        else:  # buy_price >= 55
            special_brand_price = minPrice_SpecialBrand_buyPrice_more55

    if special_brand_price != 0:
        auxiliary_for_max = special_brand_price

    return auxiliary_for_max

df_calcs['Auxiliary for Max 2'] = df_calcs.apply(Aux_for_max_2, axis=1)

#defining the auxiliary for Max 3
def Aux_for_max_3(row):

    auxiliary_for_max = row['Auxiliary for Max 2']

    overstock_price = 0
    no_buyBox_price = 0

    if row["inv-age-181-plus-days"] > 0:
        overstock_price = row['New BreakEvenPrice'] + row['New BuyPrice'] * maxPrice_invAge_more_180_days

    if row['inv-age-91-to-180-days'] > 0:
        overstock_price = row['New BreakEvenPrice'] + row['New BuyPrice'] * maxPrice_invAge_91_180_days

    if overstock_price != 0:
        overstock_price = round(overstock_price, 2) - 0.01
        auxiliary_for_max = min(overstock_price, auxiliary_for_max)

    if not(row['Buy Box: Current'] != 0 and pd.notna(row['Buy Box: Current'])):
        if row["MaxPrice"] != 0 and pd.notna(row["MaxPrice"]):
            if auxiliary_for_max < row["MaxPrice"] and row["available"] > 0:
                no_buyBox_price = round(row["MaxPrice"] * (1 - price_reduction_if_no_buy_box), 2) - 0.01
                auxiliary_for_max = min(no_buyBox_price, auxiliary_for_max)

    return round(auxiliary_for_max, 0) - 0.01

df_calcs['Auxiliary for Max 3'] = df_calcs.apply(Aux_for_max_3, axis=1)

# identify the inventory age category
def define_inventory_category(row):

    if row["inv-age-181-plus-days"] > 0:
        return "inv-age-181+"
    elif row["inv-age-91-to-180-days"] > 0:
        return "inv-age-91-to-180-days"
    elif row["inv-age-61-to-90-days"] > 0:
        return "inv-age-61-to-90-days"
    elif row["inv-age-31-to-60-days"] > 0:
        return "inv-age-31-to-60-days"
    else:
        return "inv-age-0-to-30-days"

df_calcs['Inventory Age Category'] = df_calcs.apply(define_inventory_category, axis=1)

# Defining the strategy ID
def strategy_ID_final(row):
    
    category = row['Inventory Age Category']
    conditon = row['condition']
    strategy_id = None  

    if "fbm" in row["SKU"]:
        strategy_id = strategyID_FBM_prodcuts
    elif conditon == "Used":
        strategy_id = strategyID_USED_prodcuts
    elif category == "inv-age-181+":
        strategy_id = strategyID_invAge_more_180days
    elif category == "inv-age-91-to-180-days":
        strategy_id = strategyID_invAge_less_180days
    elif category == "inv-age-61-to-90-days":
        strategy_id = strategyID_invAge_less_90days
    elif category == "inv-age-31-to-60-days":
        strategy_id = strategyID_invAge_less_60days
    elif category == "inv-age-0-to-30-days":
        strategy_id = strategyID_invAge_less_30days

    if strategy_id is not None and strategy_id not in [strategyID_invAge_less_180days, strategyID_invAge_less_90days, strategyID_invAge_more_180days, strategyID_USED_prodcuts, strategyID_FBM_prodcuts]:

        new_fba_offers = row["Count of retrieved live offers: New, FBA"]
        lowest_fba_seller = row["Lowest FBA Seller"]

        if new_fba_offers == 1 and pd.notna(lowest_fba_seller) and "example_seller" in lowest_fba_seller.lower():
            strategy_id = strategyID_only_FBMsellers

    return strategy_id

df_calcs['New StrategyID'] = df_calcs.apply(strategy_ID_final, axis=1)

# Defining the min price
def min_price(row):
    
    min_price = row['New BreakEvenPrice']
    strategy_id = row['New StrategyID']
    inventory_age_category = row["Inventory Age Category"]

    min_as_buy_price_flag = False
    if strategy_id in [strategyID_USED_prodcuts, strategyID_FBM_prodcuts]:
        min_as_buy_price_flag = True

    if min_as_buy_price_flag:
        min_price = row["New BuyPrice"]
    else:
        if inventory_age_category == "inv-age-181+":
            multiplier = minPrice_invAge_more_180days
        elif inventory_age_category == "inv-age-91-to-180-days":
            multiplier = minPrice_invAge_less_180days
        elif inventory_age_category == "inv-age-61-to-90-days":
            multiplier = minPrice_invAge_less_90days
        elif inventory_age_category == "inv-age-31-to-60-days":
            multiplier = minPrice_invAge_less_60days
        elif inventory_age_category == "inv-age-0-to-30-days":
            multiplier = minPrice_invAge_less_30days

        if not(min_as_buy_price_flag):
            min_price = row['New BreakEvenPrice'] + (row["New BuyPrice"] * multiplier) / (1 - FBA_referral_feee_percentage - VAT_percentage)

    return round(min_price, 0) - 0.01

df_calcs['New MinPrice'] = df_calcs.apply(min_price, axis=1)

# finalising the calculation of the max price
def max_price(row):
    
    min_price = row['New MinPrice'] 
    auxiliary_max_price_3 = row['Auxiliary for Max 3']
    max_price = auxiliary_max_price_3

    if pd.isna(min_price):
        max_price = auxiliary_max_price_3

    if auxiliary_max_price_3 < min_price:
        rounded_price = math.ceil(min_price / 5) * 5 - 0.01
        if rounded_price - min_price < 2.5:
            max_price = rounded_price + 5
        else:
            max_price = rounded_price

    return max_price

df_calcs['New MaxPrice'] = df_calcs.apply(max_price, axis=1)

# setting the custom strategy name
def custom_strategy_name(row):
    strategy_id = row['New StrategyID']
    if strategy_id == -1:
        return strategyName_only_FBMsellers

df_calcs['New CustomStrategyName'] = df_calcs.apply(custom_strategy_name, axis=1)

# creating the final dataframe
df_PPP_final = df_PPP_original
df_PPP_final["MinPrice"] = df_calcs['New MinPrice'].copy()
df_PPP_final["MaxPrice"] = df_calcs['New MaxPrice'].copy()
df_PPP_final["BuyPrice"] = df_calcs['New BuyPrice'].copy()
df_PPP_final["BreakEvenPrice"] = df_calcs['New BreakEvenPrice'].copy()
df_PPP_final["StrategyID"] = df_calcs['New StrategyID'].copy()
df_PPP_final["CustomStrategyName"] = df_calcs['New CustomStrategyName'].copy()
df_PPP_final["AutomationName"] = "Example policy"
df_PPP_final["CompeteWithAmazon"] = 1

df_PPP_final.to_csv(args.output, index=False)
