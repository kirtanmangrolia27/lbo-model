"""Run the base case: print the summary, write output/lbo_output.xlsx and a returns chart."""
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from lbo.model import LBOInputs, run_lbo, sensitivity
from lbo.excel import write_workbook

p = argparse.ArgumentParser()
p.add_argument("--config", default="config/base_case.json")
p.add_argument("--out", default="output/lbo_output.xlsx")
a = p.parse_args()

inp = LBOInputs.from_json(a.config)
res = run_lbo(inp)
ex = res["exit"]
print(f"{inp.company}\nEntry EV {inp.ltm_ebitda*inp.entry_multiple:,.0f} at {inp.entry_multiple:.1f}x LTM EBITDA {inp.ltm_ebitda:,.0f}")
print(f"Sponsor equity {ex['Sponsor equity invested']:,.0f} -> exit equity {ex['Exit equity']:,.0f}")
print(f"IRR {ex['IRR']:.1%} | MOIC {ex['MOIC']:.2f}x")
for k, v in res["attribution"].items():
    print(f"  {k:28s} {v:10,.1f}")

m = np.arange(inp.entry_multiple - 2, inp.entry_multiple + 2.01, 1.0)
lev = [3.0, 3.5, 4.0, 4.5, 5.0]
sens = {
    "IRR - entry vs exit multiple": sensitivity(inp, "entry_multiple", m, "exit_multiple", m),
    "MOIC - entry vs exit multiple": sensitivity(inp, "entry_multiple", m, "exit_multiple", m, "MOIC"),
    "IRR - TLB leverage vs exit": sensitivity(inp, "senior_leverage", lev, "exit_multiple", m),
}
print("\nIRR: entry multiple (rows) vs exit multiple (cols)")
print((sens["IRR - entry vs exit multiple"] * 100).round(1).to_string())
write_workbook(res, sens, a.out)

d = res["debt"]
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(d.columns, d.loc["Total debt"], color="#1F3864", label="Total debt")
ax2 = ax.twinx(); ax2.plot(d.columns, d.loc["Total debt / EBITDA"], "o-", color="#C55A11", label="Debt / EBITDA")
ax.set_title("Deleveraging path"); ax.set_ylabel("Debt ($mm)"); ax2.set_ylabel("x EBITDA")
fig.tight_layout(); fig.savefig("output/deleveraging.png", dpi=150)
print(f"\nWrote {a.out} and output/deleveraging.png")
