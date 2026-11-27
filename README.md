# LBO Model (Python → Excel)

A full leveraged buyout model written from scratch in Python: sources and uses, a five-year operating model, a multi-tranche debt schedule with cash sweep and revolver, sponsor returns (IRR / MOIC), returns attribution and sensitivity tables. Everything is exported to a formatted Excel workbook.

## Why it matters
The LBO is the core model in private equity and leveraged finance, and a standard modeling test in banking interviews. It answers one question: given the purchase price and the debt the business can support, what return does the sponsor earn, and where does it come from (EBITDA growth, deleveraging, or multiple expansion)? Building it in code makes every link explicit, including the interest circularity that Excel models handle with iterative calculation.

## Key results (illustrative TargetCo, inputs in `config/base_case.json`, $mm)
| | |
|---|---|
| Entry EV | 2,000 (10.0x LTM EBITDA of 200) |
| Sponsor equity | 992 |
| Exit equity (Year 5, 10.0x) | 2,224 |
| **IRR / MOIC** | **17.5% / 2.24x** |

**Where the equity gain came from:** EBITDA growth +834, debt paydown and cash build +464, multiple expansion 0 (entry = exit multiple), fees and leakage −68.

**IRR (%) by entry multiple (rows) and exit multiple (columns):**

| | 8.0x | 9.0x | 10.0x | 11.0x | 12.0x |
|---|---|---|---|---|---|
| 8.0x | 23.2 | 27.1 | 30.6 | 33.8 | 36.7 |
| 9.0x | 16.0 | 19.7 | 23.0 | 26.0 | 28.8 |
| 10.0x | 10.8 | 14.3 | 17.5 | 20.4 | 23.0 |
| 11.0x | 6.7 | 10.2 | 13.2 | 15.9 | 18.5 |
| 12.0x | 3.4 | 6.7 | 9.7 | 12.4 | 14.8 |

One turn of multiple at entry moves IRR by about 4–6 points. Paying 12x and exiting at 10x cuts the IRR to 9.7%, which is why sponsors are disciplined on entry price.

![Deleveraging path](output/deleveraging.png)

## Methodology
- **Sources and uses:** debt is sized as multiples of LTM EBITDA (Term Loan B 4.0x, Senior Notes 1.5x). Sponsor equity is the plug after purchase price, transaction fees, financing fees and minimum cash.
- **Operating model:** revenue growth and margin paths, D&A, capex, change in net working capital, taxes and levered free cash flow.
- **Debt schedule:** mandatory amortization first, then a 100% cash sweep on prepayable debt. A revolver draws automatically if cash would fall below the minimum. Interest is charged on *average* balances. That creates a circular reference (interest → cash → paydown → interest), which the model solves by fixed-point iteration.
- **Returns:** exit at a multiple of Year-5 EBITDA. Sponsor IRR and MOIC. The attribution splits the equity gain into EBITDA growth, multiple expansion, debt paydown and fees.
- **Sensitivities:** IRR and MOIC across entry × exit multiple, and IRR across leverage × exit multiple.
- **Credit stats:** total debt / EBITDA and EBITDA / interest each year.

## Project structure
```
run.py               prints the summary, writes Excel and chart (--config for any deal)
lbo/model.py         engine: S&U, operating model, debt schedule, returns, sensitivities
lbo/excel.py         formatted workbook export
config/base_case.json illustrative deal inputs
tests/test_lbo.py    7 tests
output/              lbo_output.xlsx and deleveraging.png
```

## How to run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py                         # base case
python run.py --config my_case.json   # any other deal
pytest -q                             # 7 tests
```
The tests check that sources = uses, IRR is consistent with MOIC, debt never goes negative, cash never drops below the minimum, the attribution sums exactly to the equity gain, the revolver draws when cash is short, and a higher exit multiple raises IRR.

## Tech stack
Python 3.11+, NumPy, pandas, openpyxl (formatted Excel), matplotlib.

## Limitations and next steps
- TargetCo and its inputs are illustrative, not a real company.
- Annual periods only. No PIK interest, management rollover, dividend recaps or covenant tests.
- Next steps: a downside case with covenant headroom, PIK and preferred tranches, and quarterly debt schedules.
