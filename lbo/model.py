"""Leveraged buyout model.

Mechanics follow a standard banker LBO:
  1. Sources & Uses at close (debt sized as a multiple of LTM EBITDA, sponsor equity is the plug).
  2. Five-year operating model (revenue, EBITDA, D&A, capex, change in NWC, taxes).
  3. Debt schedule: mandatory amortization, then an optional cash sweep on prepayable
     tranches, with a revolver that draws if cash would fall below the minimum.
     Interest is charged on the AVERAGE balance, which makes interest depend on the
     repayment it funds (a circular reference). We solve it by fixed-point iteration,
     the same thing Excel does with iterative calculation turned on.
  4. Exit at a multiple of final-year EBITDA -> sponsor IRR and MOIC, plus a returns
     attribution (EBITDA growth vs multiple expansion vs debt paydown).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass
class LBOInputs:
    company: str
    ltm_revenue: float
    ltm_ebitda_margin: float
    entry_multiple: float
    existing_net_debt: float
    years: int
    revenue_growth: list
    ebitda_margin: list
    da_pct_revenue: float
    capex_pct_revenue: float
    nwc_pct_revenue: float
    tax_rate: float
    minimum_cash: float
    transaction_fee_pct_ev: float
    financing_fee_pct_debt: float
    financing_fee_amort_years: int
    cash_interest_rate: float
    revolver: dict
    tranches: list
    exit_multiple: float
    extra: dict = field(default_factory=dict)

    @classmethod
    def from_json(cls, path) -> "LBOInputs":
        return cls(**json.loads(Path(path).read_text()))

    @property
    def ltm_ebitda(self) -> float:
        return self.ltm_revenue * self.ltm_ebitda_margin


def irr(cash_flows, lo=-0.99, hi=10.0, tol=1e-10) -> float:
    """IRR by bisection (robust for the one sign change an LBO has)."""
    def npv(r):
        return sum(cf / (1 + r) ** t for t, cf in enumerate(cash_flows))
    f_lo, f_hi = npv(lo), npv(hi)
    if f_lo * f_hi > 0:
        return float("nan")
    for _ in range(300):
        mid = (lo + hi) / 2
        f_mid = npv(mid)
        if abs(f_mid) < tol:
            break
        if f_lo * f_mid < 0:
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return mid


def sources_and_uses(inp: LBOInputs) -> tuple[dict, dict]:
    ev = inp.ltm_ebitda * inp.entry_multiple
    debt = {t["name"]: t["ebitda_multiple"] * inp.ltm_ebitda for t in inp.tranches}
    total_debt = sum(debt.values())
    txn_fees = ev * inp.transaction_fee_pct_ev
    fin_fees = total_debt * inp.financing_fee_pct_debt
    uses = {
        "Purchase equity": ev - inp.existing_net_debt,
        "Refinance existing net debt": inp.existing_net_debt,
        "Cash to balance sheet": inp.minimum_cash,
        "Transaction fees": txn_fees,
        "Financing fees": fin_fees,
    }
    total_uses = sum(uses.values())
    sources = dict(debt)
    sources["Sponsor equity"] = total_uses - total_debt
    return sources, uses


def run_lbo(inp: LBOInputs, iterations: int = 100) -> dict:
    n = inp.years
    sources, uses = sources_and_uses(inp)
    equity0 = sources["Sponsor equity"]
    fin_fee_amort = uses["Financing fees"] / inp.financing_fee_amort_years

    # ---- operating model (does not depend on financing) ----
    rev = [inp.ltm_revenue]
    for g in inp.revenue_growth[:n]:
        rev.append(rev[-1] * (1 + g))
    rev = np.array(rev)
    ebitda = np.r_[inp.ltm_ebitda, rev[1:] * np.array(inp.ebitda_margin[:n])]
    da = rev * inp.da_pct_revenue
    capex = rev * inp.capex_pct_revenue
    nwc = rev * inp.nwc_pct_revenue
    d_nwc = np.r_[0.0, np.diff(nwc)]

    names = [t["name"] for t in inp.tranches]
    beg = {k: np.zeros(n + 1) for k in names}
    end = {k: np.zeros(n + 1) for k in names}
    mand = {k: np.zeros(n + 1) for k in names}
    sweep = {k: np.zeros(n + 1) for k in names}
    intr = {k: np.zeros(n + 1) for k in names}
    for k in names:
        end[k][0] = sources[k]
    original = {k: sources[k] for k in names}
    rcf_beg, rcf_end, rcf_draw, rcf_int = (np.zeros(n + 1) for _ in range(4))
    cash_beg, cash_end, cash_int = (np.zeros(n + 1) for _ in range(3))
    cash_end[0] = inp.minimum_cash
    ni = np.zeros(n + 1); taxes = np.zeros(n + 1); ebt = np.zeros(n + 1)
    fcf = np.zeros(n + 1); total_interest = np.zeros(n + 1)

    for y in range(1, n + 1):
        for k in names:
            beg[k][y] = end[k][y - 1]
        rcf_beg[y] = rcf_end[y - 1]
        cash_beg[y] = cash_end[y - 1]
        # guess: interest on beginning balances, then iterate to average-balance interest
        for k in names:
            end[k][y] = beg[k][y]
        rcf_end[y] = rcf_beg[y]; cash_end[y] = cash_beg[y]
        for _ in range(iterations):
            for k, t in zip(names, inp.tranches):
                intr[k][y] = t["rate"] * (beg[k][y] + end[k][y]) / 2
            rcf_int[y] = (inp.revolver["rate"] * (rcf_beg[y] + rcf_end[y]) / 2
                          + inp.revolver["undrawn_fee"] * (inp.revolver["commitment"] - (rcf_beg[y] + rcf_end[y]) / 2))
            cash_int[y] = inp.cash_interest_rate * (cash_beg[y] + cash_end[y]) / 2
            total_interest[y] = sum(intr[k][y] for k in names) + rcf_int[y] - cash_int[y]
            ebit = ebitda[y] - da[y]
            ebt[y] = ebit - total_interest[y] - fin_fee_amort
            taxes[y] = max(ebt[y], 0) * inp.tax_rate
            ni[y] = ebt[y] - taxes[y]
            fcf[y] = ni[y] + da[y] + fin_fee_amort - capex[y] - d_nwc[y]  # levered FCF before debt repayment

            avail = cash_beg[y] + fcf[y] - inp.minimum_cash
            # mandatory amortization comes first
            new_end = {}
            for k, t in zip(names, inp.tranches):
                mand[k][y] = min(original[k] * t["amort_pct"], beg[k][y])
            avail -= sum(mand[k][y] for k in names)
            # revolver: repay first if cash allows, draw if short
            if avail < 0:
                draw = min(-avail, inp.revolver["commitment"] - rcf_beg[y])
                rcf_draw[y] = draw
                avail += draw
            else:
                repay = min(avail, rcf_beg[y])
                rcf_draw[y] = -repay
                avail -= repay
            # cash sweep on prepayable tranches in seniority order
            for k, t in zip(names, inp.tranches):
                room = beg[k][y] - mand[k][y]
                sweep[k][y] = min(max(avail, 0), room) if t["prepayable"] else 0.0
                avail -= sweep[k][y]
                new_end[k] = beg[k][y] - mand[k][y] - sweep[k][y]
            new_rcf = rcf_beg[y] + rcf_draw[y]
            new_cash = inp.minimum_cash + avail
            delta = sum(abs(new_end[k] - end[k][y]) for k in names) + abs(new_rcf - rcf_end[y]) + abs(new_cash - cash_end[y])
            for k in names:
                end[k][y] = new_end[k]
            rcf_end[y] = new_rcf; cash_end[y] = new_cash
            if delta < 1e-9:
                break

    total_debt = sum(end[k] for k in names) + rcf_end
    net_debt = total_debt - cash_end
    exit_ev = ebitda[n] * inp.exit_multiple
    exit_equity = exit_ev - net_debt[n]
    flows = [-equity0] + [0.0] * (n - 1) + [exit_equity]
    moic = exit_equity / equity0
    sponsor_irr = irr(flows)

    # returns attribution (equity value creation split three ways)
    entry_ev = inp.ltm_ebitda * inp.entry_multiple
    entry_net_debt = sum(original.values()) - inp.minimum_cash
    gain = exit_equity - equity0
    attribution = {
        "EBITDA growth": (ebitda[n] - ebitda[0]) * inp.entry_multiple,
        "Multiple expansion": (inp.exit_multiple - inp.entry_multiple) * ebitda[n],
        "Debt paydown & cash build": entry_net_debt - net_debt[n],
        "Fees & leakage": gain - ((ebitda[n] - ebitda[0]) * inp.entry_multiple
                                  + (inp.exit_multiple - inp.entry_multiple) * ebitda[n]
                                  + entry_net_debt - net_debt[n]),
    }

    years = ["Close"] + [f"Year {i}" for i in range(1, n + 1)]
    ops = pd.DataFrame({
        "Revenue": rev, "Revenue growth": np.r_[np.nan, inp.revenue_growth[:n]],
        "EBITDA": ebitda, "EBITDA margin": ebitda / rev, "D&A": da, "EBIT": ebitda - da,
        "Net interest expense": total_interest, "Financing fee amortization": np.r_[0, [fin_fee_amort] * n],
        "Pre-tax income": ebt, "Taxes": taxes, "Net income": ni,
        "Capex": capex, "Change in NWC": d_nwc, "Levered FCF": fcf,
    }, index=years).T
    debt_rows = {}
    for k in names:
        debt_rows[f"{k} - beginning"] = beg[k]
        debt_rows[f"{k} - mandatory amortization"] = -mand[k]
        debt_rows[f"{k} - cash sweep"] = -sweep[k]
        debt_rows[f"{k} - ending"] = end[k]
        debt_rows[f"{k} - interest"] = intr[k]
    debt_rows.update({"Revolver - draw/(repay)": rcf_draw, "Revolver - ending": rcf_end,
                      "Revolver - interest & fees": rcf_int, "Cash - ending": cash_end,
                      "Total debt": total_debt, "Net debt": net_debt,
                      "Total debt / EBITDA": total_debt / ebitda,
                      "EBITDA / cash interest": np.where(total_interest > 0, ebitda / np.maximum(total_interest, 1e-9), np.nan)})
    debt = pd.DataFrame(debt_rows, index=years).T

    return {
        "inputs": inp, "sources": sources, "uses": uses, "operating": ops, "debt": debt,
        "exit": {"Exit EBITDA": ebitda[n], "Exit multiple": inp.exit_multiple, "Exit EV": exit_ev,
                 "Less: net debt": net_debt[n], "Exit equity": exit_equity,
                 "Sponsor equity invested": equity0, "MOIC": moic, "IRR": sponsor_irr},
        "attribution": attribution,
    }


def sensitivity(inp: LBOInputs, row_field: str, row_vals, col_field: str, col_vals, metric="IRR") -> pd.DataFrame:
    """Two-way data table, e.g. IRR across entry vs exit multiple."""
    import copy
    out = pd.DataFrame(index=row_vals, columns=col_vals, dtype=float)
    for r in row_vals:
        for c in col_vals:
            x = copy.deepcopy(inp)
            _set(x, row_field, r); _set(x, col_field, c)
            out.loc[r, c] = run_lbo(x)["exit"][metric]
    out.index.name, out.columns.name = row_field, col_field
    return out


def _set(inp, field_name, value):
    if field_name == "senior_leverage":   # scales Term Loan B multiple
        inp.tranches[0]["ebitda_multiple"] = value
    else:
        setattr(inp, field_name, value)
