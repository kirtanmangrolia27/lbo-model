# LBO Model (Python → Excel)

A full leveraged buyout model written from scratch in Python. It builds sources & uses, a five-year operating model, a multi-tranche debt schedule with a cash sweep and revolver, and sponsor returns (IRR / MOIC), then exports everything to a formatted Excel workbook with sensitivity tables.

## What it does
- **Sources & Uses** – debt sized as multiples of LTM EBITDA (Term Loan B 4.0x, Senior Notes 1.5x); sponsor equity is the plug after purchase price, transaction fees, financing fees and minimum cash.
- **Operating model** – revenue growth and margin paths, D&A, capex, change in net working capital, taxes, levered free cash flow.
- **Debt schedule** – mandatory amortization, then a 100% cash sweep on prepayable debt; a revolver draws automatically if cash would fall below the minimum. Interest is charged on **average** balances, which creates a circular reference (interest → cash → paydown → interest); it is solved by fixed-point iteration.
- **Returns** – exit at a multiple of Year-5 EBITDA, sponsor IRR and MOIC, and a returns attribution that splits equity value creation into EBITDA growth, multiple expansion, and debt paydown.
- **Sensitivities** – IRR and MOIC across entry × exit multiple, and IRR across leverage × exit multiple.
- **Credit stats** – total debt / EBITDA and EBITDA / interest each year.

## Base case result (illustrative $mm inputs in `config/base_case.json`)
| | |
|---|---|
| Entry EV | 2,000 (10.0x LTM EBITDA of 200) |
| Sponsor equity | 992.5 |
| Exit equity (Yr 5, 10.0x) | 2,223.6 |
| **IRR / MOIC** | **17.5% / 2.24x** |
| Leverage | 5.5x at close → 2.2x at exit |

Value creation: EBITDA growth +834, debt paydown +464, multiple expansion 0, fees −68.

## Run it
```bash
pip install -r requirements.txt
python run.py                       # prints summary, writes output/lbo_output.xlsx + output/deleveraging.png
python run.py --config my_case.json # any other deal
pytest -q                           # 7 tests
```

## Tests
Sources = uses; IRR is consistent with MOIC; debt never goes negative and cash never drops below the minimum; returns attribution sums exactly to the equity gain; the revolver draws when cash is short; a higher exit multiple raises IRR.

## Files
`lbo/model.py` (engine) · `lbo/excel.py` (workbook export) · `run.py` · `tests/` · `EXPLAINER.md` (one-page study guide)

Inputs are illustrative, not a real company.
