# LBO – one-page study guide

**The idea.** A private equity sponsor buys a company using mostly borrowed money, uses the company's own cash flow to pay that debt down, and sells it in ~5 years. Equity returns come from three places: **EBITDA growth**, **multiple expansion**, and **debt paydown**. Leverage magnifies all of it.

**Walk-through of this model (say this in an interview):**
1. *Purchase price* = 10.0x LTM EBITDA of $200mm = $2,000mm EV.
2. *Sources & uses.* Uses: $2,000 equity purchase + $40 transaction fees + $27.5 financing fees + $25 cash = $2,092.5. Sources: $800 TLB (4.0x) + $300 notes (1.5x) = $1,100 debt (5.5x); sponsor writes the rest, $992.5.
3. *Operating model.* Revenue grows 6%→4%, margin expands 20%→22%. Levered FCF = net income + D&A + non-cash fee amortization − capex − increase in NWC.
4. *Debt schedule.* Each year pay mandatory amortization (1% of TLB), then sweep all excess cash above the $25mm minimum into the TLB. Notes can't be prepaid. If cash is short, draw the revolver.
5. *Circularity.* Interest on the average balance depends on how much you repay, which depends on FCF, which depends on interest. Iterate until it converges (Excel: enable iterative calc).
6. *Exit.* Year-5 EBITDA $283mm × 10.0x = $2,834 EV; less $611 net debt = $2,224 equity. MOIC 2.24x, IRR 17.5%.

**Numbers to remember**
- MOIC → IRR over 5 yrs: 2.0x ≈ 15%, 2.5x ≈ 20%, 3.0x ≈ 25%.
- IRR is very sensitive to entry multiple: 8x entry → 30.6%, 12x entry → 9.7% (same 10x exit).
- Leverage went 5.5x → 2.2x; interest coverage 2.3x → 4.5x.

**Likely interview questions**
- *Why use debt?* Cheaper than equity (tax-deductible interest, lower required return), so less equity is needed → higher returns on that equity.
- *What makes a good LBO candidate?* Stable, predictable cash flow, low capex needs, strong market position, room to cut costs, a realistic exit.
- *Walk me through a paper LBO.* Buy $100 EBITDA at 5x = $500, 60% debt. EBITDA grows to $130, sell at 5x = $650, debt paid down to $200 → equity $450 vs $200 in = 2.25x.
- *What hurts returns?* Higher entry price, lower exit multiple, weaker growth, higher rates, more fees, longer hold (IRR) if value isn't growing.
- *Why does the revolver exist?* Liquidity backstop for seasonal or downside shortfalls; repaid first when cash is available.

**Limitations (be honest if asked).** Illustrative inputs, annual periods, no management rollover/options, no PIK or dividend recap, simple tax (no NOLs or interest-deductibility cap).
