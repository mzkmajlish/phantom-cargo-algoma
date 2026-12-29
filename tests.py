"""Checks the model against totals printed in Algoma's filings, and Excel against Python.

Run: python tests.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "model"))
import algoma_model as m  # noqa: E402


def close(a, b, tol=0.01):
    assert abs(a - b) <= tol, f"{a} is not {b}"


def test_segments_add_up_to_reported_operating_earnings():
    oe = m.F["segment_operating_earnings"]
    for period, printed in (("fy25", 80198), ("9m25", 50250), ("9m26", 69801)):
        close(sum(oe[s][period] for s in m.SEGMENTS), printed)


def test_depreciation_adds_up():
    da = m.F["segment_da"]
    for period, printed in (("fy25", 85929), ("9m25", 60571), ("9m26", 67820)):
        close(sum(da[s][period] for s in m.SEGMENTS), printed)


def test_company_ebitda_matches_its_presentation():
    s = m.segment_ebitda()
    close(s["company_reported"], 253.2, 0.05)  # Nov 2026 presentation, p3
    # My segments plus joint ventures, plus the one paper gain the company leaves in, give the same total.
    close(s["total"] + m.F["left_in_last_12_months"]["derivative_paper_gain"] / 1000, s["company_reported"], 0.001)


def test_half_of_the_cement_gain_was_a_markup():
    g = m.F["cement_gain_at_100_percent"]
    close((g["gain_on_the_51_sold"] + g["markup_of_the_49_kept"]) / 2, m.F["one_offs"]["q4_25_cement_sale_gain"], 1)


def test_unpaid_bills_match_the_jump_in_overhead():
    # Overhead in Q4 2025 less Q4 2024, lake ships plus ocean ships (AR25 p43 and p45, Q3-25).
    lakes, ocean = (17298 - 11451) - (14320 - 10787), (7357 - 1316) - (1873 - 1393)
    x = m.F["left_in_last_12_months"]
    close(ocean, x["unpaid_bills_ocean"])
    close(lakes + ocean, x["unpaid_bills"], 5)


def test_return_on_equity_uses_the_companys_method():
    # The company's 2025 figure is 7.84%: adjusted earnings over average equity (AR25 p42).
    close(74815 / ((1008340 + 899848) / 2) * 100, m.F["history"]["2025"][4], 0.005)


def test_like_for_like_total_is_what_the_price_needs():
    close(m.like_for_like()["total"], m.what_the_price_needs()["ebitda_needed"], 1)


def test_my_2025_clean_earnings_match_the_companys_adjusted_figure():
    o, n = m.F["one_offs"], m.F["net_earnings"]
    close(n["fy25"] - o["q4_25_cement_sale_gain"] + o["q4_25_receivable_writedown_after_tax"], 74815)  # AR25 p42


def test_tax_on_the_lake_ship_gain_matches_the_tax_line():
    # Dry-bulk tax was 13,238 on operating earnings of 39,636 plus the gain (Q3-26 p7).
    gain, t = m.F["one_offs"]["9m26_dry_bulk_ship_gain_pre_tax"], m.F["tax_rate"]
    close(13238 - 39636 * t, gain * t / 2, 15)


def test_fleet_count_matches_the_company():
    lakes = [v for v in m.FLEET if v["market"] == "Great Lakes"]
    assert sum(v["type"] == "self-unloader" for v in lakes) == 14
    assert sum(v["type"] == "gearless bulker" for v in lakes) == 9
    assert sum(v["market"] == "Canadian tanker" for v in m.FLEET) == 10


def test_backsolve_returns_the_price():
    base, need = m.A["scenarios"]["base"], m.what_the_price_needs()
    close(m.value({**base, "dry_bulk": need["dry_bulk_needed"]})["per_share"], m.F["price"]["value"])
    close(m.value(base, r=need["return_at_price"])["per_share"], m.F["price"]["value"])


def test_american_steamship_table_adds_up():
    a = m.F["fleet_deals"]["american_steamship"]
    costs = a["maintenance"] + a["operating_costs"] + a["depreciation"] + a["interest"] + a["other_expense"]
    close(a["revenue"] - costs + a["one_time_gain"], a["segment_profit_2019"], 0.05)


def test_excel_matches_python():
    from openpyxl import load_workbook
    wb = load_workbook(ROOT / "model" / "Algoma_model.xlsx", data_only=True)
    v, out = wb["Valuation"], m.run()
    for col, name in (("B", "bear"), ("C", "base"), ("D", "bull")):
        close(v[f"{col}15"].value, out["scenarios"][name]["per_share"], 0.001)
    close(v["B20"].value, out["target_12m"], 0.001)
    close(v["B22"].value, out["price_needs"]["ebitda_needed"], 0.001)
    close(wb["Clean earnings"]["C11"].value, out["earnings"]["clean_eps"], 0.0001)
    q, d, y, e = wb["Like for like"], wb["Fleet deals"], wb["Five years"], wb["Clean earnings"]
    close(q["C9"].value, out["like_for_like"]["total"], 0.001)
    close(q["C10"].value, out["like_for_like"]["value_if_it_repeats"], 0.001)
    close(q["D10"].value, out["scenarios"]["base"]["per_share"], 0.001)
    close(q["B20"].value, out["ocean"]["value_if_last_quarter_is_normal"], 0.001)
    close(e["B20"].value, out["earnings"]["clean_eps_change"], 0.00001)
    close(e["C28"].value, out["everything_added_back"]["eps"], 0.0001)
    for row, x in zip(range(5, 12), out["multiples"].values()):
        close(d[f"D{row}"].value, x, 0.001)
    for c, x in zip("BCDEFG", out["five_years"].values()):
        close(y[f"{c}10"].value / 1000, x["net_debt"], 0.001)
        close(y[f"{c}13"].value * 100, x["roe"], 0.001)
        close(y[f"{c}14"].value, x["pb"], 0.0001)
    for row, x in zip(range(36, 41), out["what_moves_it"].values()):
        close(v[f"B{row}"].value, x, 0.001)
    for i, r in enumerate(out["sensitivity"].values()):
        for c, x in zip("BCDEF", r.values()):
            close(v[f"{c}{27 + i}"].value, x, 0.001)


if __name__ == "__main__":
    tests = [f for n, f in list(globals().items()) if n.startswith("test_")]
    for f in tests:
        f()
        print("ok  ", f.__name__)
    print(f"{len(tests)} checks passed")
