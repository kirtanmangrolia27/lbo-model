import copy
from lbo.model import LBOInputs, run_lbo, irr

BASE = LBOInputs.from_json("config/base_case.json")


def test_sources_equal_uses():
    r = run_lbo(BASE)
    assert abs(sum(r["sources"].values()) - sum(r["uses"].values())) < 1e-6


def test_irr_matches_moic():
    ex = run_lbo(BASE)["exit"]
    assert abs((1 + ex["IRR"]) ** BASE.years - ex["MOIC"]) < 1e-6


def test_irr_function():
    assert abs(irr([-100, 0, 0, 0, 0, 161.051]) - 0.10) < 1e-8


def test_debt_never_negative_and_cash_at_min():
    d = run_lbo(BASE)["debt"]
    assert (d.loc[[i for i in d.index if i.endswith("ending")]] >= -1e-9).all().all()
    assert (d.loc["Cash - ending"] >= BASE.minimum_cash - 1e-6).all()


def test_attribution_sums_to_equity_gain():
    r = run_lbo(BASE)
    gain = r["exit"]["Exit equity"] - r["exit"]["Sponsor equity invested"]
    assert abs(sum(r["attribution"].values()) - gain) < 1e-6


def test_higher_exit_multiple_raises_irr():
    hi = copy.deepcopy(BASE); hi.exit_multiple += 1
    assert run_lbo(hi)["exit"]["IRR"] > run_lbo(BASE)["exit"]["IRR"]


def test_revolver_draws_when_cash_short():
    x = copy.deepcopy(BASE)
    x.ebitda_margin = [0.05] * 5          # crushed margins -> FCF can't cover interest
    d = run_lbo(x)["debt"]
    assert d.loc["Revolver - ending"].max() > 0
