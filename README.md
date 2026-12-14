# E-commerce marketplace operations

The repricing script joins Amazon marketplace, pricing and inventory exports, recalculates break-even and price bounds, and selects a strategy based on inventory age, condition, fulfilment method and market conditions. I also used the SKU convention to recover purchase costs for Sellerboard and generate initial listing prices from purchase reports.

```text
Pricing + Keepa + inventory exports -> break-even and strategy rules -> price preview
Purchase report -> SKU and initial price -> cost recovery from SKU
```

## Try it locally

```sh
python -m pip install -r requirements.txt
python demo.py --output example_run
python -m unittest discover -s tests -v
```

Example output from the fictional data (amounts in GBP):

| Product | Cost | Break-even | Min | Max |
|---|---:|---:|---:|---:|
| A | 5.00 | 9.77 | 10.99 | 14.99 |
| B | 40.00 | 50.65 | 51.99 | 57.99 |

`repricing_preview.py` writes a local CSV. `listing_preview.py` generates SKU and initial price previews; `prepare_cost_updates.py` creates a cost report and a separate error report for unrecognised SKUs.

## About this version

The commercial configuration is fictional. Duplicate market ASINs are removed as in the original code, and joins reject duplicate inventory SKUs rather than shifting values between products. Invalid cost records are kept only in the error report. Live repricing, listing, compliance-template generation and cost upload have been omitted.

The original rounding and used/FBM rules can produce minimum prices below break-even; they have been retained, not established as a recommended clearance policy. The historical cap precedence for simultaneous older stock bands is also retained pending confirmation. The outputs are examples to inspect, not ready-to-upload pricing instructions.

This public version includes offline adaptations, fictional examples, tests and review corrections. The original strategy selection and price calculation rules are the basis of the preview.
