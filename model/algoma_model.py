"""Algoma Central (TSX: ALC): what are the earnings, and what are they worth?

Every input comes from data/filings.json (with page references) or
model/assumptions.json (my judgement calls). Run: python model/algoma_model.py
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
F = json.loads((ROOT / "data" / "filings.json").read_text())
A = json.loads((ROOT / "model" / "assumptions.json").read_text())
FLEET = list(csv.DictReader((ROOT / "data" / "fleet.csv").open()))
SEGMENTS = ("dry_bulk", "tankers", "ocean", "corporate")


def trailing(fy25, nine25, nine26):
    """Twelve months to Sep 30, 2026 = full 2025 - first nine months 2025 + first nine months 2026."""
    return fy25 - nine25 + nine26


def clean_earnings():
    """Strip one-time items out of trailing net earnings (C$ thousands)."""
    n, o, t = F["net_earnings"], F["one_offs"], F["tax_rate"]
    reported = trailing(n["fy25"], n["9m25"], n["9m26"])
    # Only half of a Canadian capital gain is taxed, which matches the tax line in the Q3 report.
    ship_gain_net = o["9m26_dry_bulk_ship_gain_pre_tax"] * (1 - t / 2)
    steps = {
        "Cement ships: 51% sold": -o["q4_25_cement_sale_gain"],
        "Lake ship sold": -ship_gain_net,
        "Two ocean ships sold": -o["9m26_ocean_ships_gain"],
        "Bargain purchase and land": -(o["9m26_acquisition_gain"] + o["9m26_land_gain"]),
        "One-time losses added back": o["q4_25_receivable_writedown_after_tax"] + o["9m26_jv_sale_losses"],
    }
    clean = reported + sum(steps.values())
    nine_prior = n["9m25"] - o["9m25_jv_sale_gain"]
    prior = nine_prior + (n["fy24"] - n["9m24"]) - o["q4_24_impairment_reversal_net"] + o["q4_24_jv_sale_losses"]
    nine_clean = clean - (n["fy25"] - n["9m25"]) + o["q4_25_cement_sale_gain"] - o["q4_25_receivable_writedown_after_tax"]
    sh = F["shares_k"]["value"]
    p, p0 = F["price"]["value"], F["price"]["year_ago"]
    return {
        "reported": reported, "steps": steps, "clean": clean, "prior_clean": prior,
        "reported_eps": reported / sh, "clean_eps": clean / sh, "prior_clean_eps": prior / sh,
        "steps_eps": {k: v / sh for k, v in steps.items()},
        "one_time_share": 1 - clean / reported,
        "pe_reported": p / (reported / sh), "pe_clean": p / (clean / sh), "pe_year_ago": p0 / (prior / sh),
        "price_change": p / p0 - 1, "clean_eps_change": clean / prior - 1,
        "nine_month_clean": nine_clean, "nine_month_clean_change": nine_clean / nine_prior - 1,
        "q4_25_reported_eps": (n["fy25"] - n["9m25"]) / sh,
        "q4_25_clean_eps": (n["fy25"] - n["9m25"] - o["q4_25_cement_sale_gain"] + o["q4_25_receivable_writedown_after_tax"]) / sh,
    }


def pool_step_up():
    """How much bigger Algoma's share of the ocean pool got in June 2026 (about 40% to 50%)."""
    d = F["pool_deal"]
    return d["pro_forma_9m_revenue"] / (d["ocean_revenue_9m26"] - d["contributed_revenue"])


def q4_25_ocean(what="ebitda"):
    """Fourth quarter 2025 for the ocean ships, with that quarter's unpaid bill added back."""
    oe, da = F["segment_operating_earnings"]["ocean"], F["segment_da"]["ocean"]
    q = oe["fy25"] - oe["9m25"] + F["left_in_last_12_months"]["unpaid_bills_ocean"]
    return q + da["fy25"] - da["9m25"] if what == "ebitda" else q


def everything_added_back():
    """The kindest version: also add back unpaid bills, deal costs and currency losses, and a full year of the June deal."""
    x, d, t = F["left_in_last_12_months"], F["pool_deal"], F["tax_rate"]
    lake_bills = x["unpaid_bills"] - x["unpaid_bills_ocean"]
    months_missing = 8.6  # Oct 1, 2025 to Jun 17, 2026
    parts = {
        "unpaid_bills": x["unpaid_bills_ocean"] + lake_bills * (1 - t),
        "deal_costs": x["deal_costs"] * (1 - t),
        "currency_and_derivative": x["company_fx_loss"] - x["jv_fx_gain"] - x["derivative_paper_gain"],
        "full_year_of_june_deal": (d["pro_forma_9m_net"] - d["contributed_net"]) + pool_step_up() * q4_25_ocean("earnings")
        - d["price"] * A["borrowing_cost"] * months_missing / 12 * (1 - t),
    }
    eps = (clean_earnings()["clean"] + sum(parts.values())) / F["shares_k"]["value"]
    return {"parts": parts, "eps": eps, "pe": F["price"]["value"] / eps}


def screen_after_q4(q4_26_eps):
    """Trailing P/E a stock site will show once Q4 2025 drops out of the window."""
    sh = F["shares_k"]["value"]
    eps = F["net_earnings"]["9m26"] / sh + q4_26_eps
    return eps, F["price"]["value"] / eps


def segment_ebitda():
    oe, da = F["segment_operating_earnings"], F["segment_da"]
    keys = ("fy25", "9m25", "9m26")
    out = {s: trailing(*[oe[s][k] + da[s][k] for k in keys]) / 1000 for s in SEGMENTS}
    out["wholly_owned"] = sum(out[s] for s in SEGMENTS)
    lines = [v for k, v in F["joint_ventures"].items() if k not in ("_note", "source")]
    out["joint_ventures"] = sum(trailing(*[v[k] for k in keys]) for v in lines) / 1000
    out["total"] = out["wholly_owned"] + out["joint_ventures"]
    # The company's own total also counts a C$1.2M paper gain on a derivative.
    out["company_reported"] = trailing(*[F["ebitda_total"][k] for k in keys]) / 1000
    out["depreciation"] = sum(trailing(*[da[s][k] for k in keys]) for s in SEGMENTS) / 1000
    return out


def renewal_charge():
    """What it really costs per year to keep the fleet the same age (C$ millions)."""
    rv, life = F["company_replacement_value"], A["useful_life_years"]
    lakes = sum(1 for v in FLEET if v["market"] == "Great Lakes" and v["owned"] == "1")
    tankers = sum(1 for v in FLEET if v["market"] == "Canadian tanker")
    per_ship = rv["canadian_fleet"] / 1000 / (lakes + tankers)
    ocean_value = (rv["fleet_total"] - rv["canadian_fleet"]) / 1000
    m = F["maintenance_capital"]
    dry_dock = (m["fy23"] + m["fy24"] + m["fy25"]) / 3000
    c = {
        "lakes": lakes * per_ship / life["great_lakes_dry_bulk"],
        "tankers": tankers * per_ship / life["canadian_tankers"],
        "ocean": ocean_value / life["ocean"],
        "dry_dock": dry_dock,
        "per_ship": per_ship,
    }
    c["total"] = c["lakes"] + c["tankers"] + c["ocean"] + dry_dock
    c["canadian"] = c["lakes"] + c["tankers"] + dry_dock * A["canadian_share_of_dry_dock"]
    return c


def bridge():
    """Net debt and other items between the value of the ships and the value of a share (C$ millions)."""
    b = F["balance_sheet"]
    net_debt = (b["long_term_debt_principal"] + b["short_term_borrowings"] - b["cash"] + b["special_dividend_paid_oct_2026"]) / 1000
    other = (b["instalments_receivable"] + b["vessels_under_construction"]) / 1000
    o, p = F["options_k"], F["price"]["value"]
    shares = (F["shares_k"]["value"] + o["value"] * max(0, 1 - o["strike"] / p)) / 1000
    return {"net_debt": net_debt, "other_assets": other, "jv_book": b["joint_ventures_book"] / 1000, "diluted_shares": shares}


def value(s, r=None, g=None):
    """Value per share for one scenario: cash after replacing ships, held forever, growing at g."""
    r = A["discount_rate"] if r is None else r
    g = A["growth"] if g is None else g
    c, b = renewal_charge(), bridge()
    ebitda = sum(s[k] for k in SEGMENTS)
    taxable = s["dry_bulk"] + s["tankers"] + s["corporate"] - c["canadian"]
    tax = max(0, taxable) * F["tax_rate"]  # the ocean fleet is Bermuda based and pays none
    cash = ebitda - c["total"] - tax
    ships = cash / (r - g)
    jv = b["jv_book"] * s["jv_multiple_of_book"]
    equity = ships + jv + b["other_assets"] - b["net_debt"]
    return {"ebitda": ebitda, "renewal": c["total"], "tax": tax, "cash": cash, "ships": ships, "jv": jv,
            "equity": equity, "per_share": equity / b["diluted_shares"]}


def like_for_like():
    """Last 12 months as if the June deal had been there all year, without unpaid bills or deal costs (C$ millions)."""
    s, x, d, da = segment_ebitda(), F["left_in_last_12_months"], F["pool_deal"], F["segment_da"]["ocean"]
    step = pool_step_up()
    first_half_da = da["9m26"] - d["ocean_da_q3_26"]
    jan_to_jun = d["pro_forma_9m_net"] - d["contributed_net"] + first_half_da * step * 168 / 181  # 168 days to Jun 17
    oct_to_dec = step * q4_25_ocean()
    out = {
        "dry_bulk": s["dry_bulk"] + (x["unpaid_bills"] - x["unpaid_bills_ocean"]) / 1000,
        "tankers": s["tankers"],
        "ocean": s["ocean"] + (x["unpaid_bills_ocean"] + jan_to_jun + oct_to_dec) / 1000,
        "corporate": s["corporate"] + x["deal_costs"] / 1000,
    }
    total = sum(out.values())
    out["value_if_it_repeats"] = value({**out, "jv_multiple_of_book": 1.0})["per_share"]
    out["total"] = total
    return out


def ocean_checks():
    """What a normal year for the ocean ships could be, at the new 50% share (C$ millions)."""
    h, step, bill = F["ocean_history"], pool_step_up(), F["left_in_last_12_months"]["unpaid_bills_ocean"]
    years = ("2023", "2024", "2025")
    avg = (sum(h[y][0] + h[y][1] for y in years) + bill) / 3000 * (1 + step)
    last_quarter = (h["q3_26_operating_earnings"] + F["pool_deal"]["ocean_da_q3_26"]) * 4 / 1000
    return {"average_2023_2025_at_new_share": avg, "last_quarter_times_four": last_quarter,
            "dry_dock_days_average": sum(h[y][2] for y in years) / 3, "dry_dock_days_9m26": h["9M 2026"][2],
            "value_if_last_quarter_is_normal": value({**A["scenarios"]["base"], "ocean": last_quarter})["per_share"]}


def fleet_multiples():
    """What the market, and past buyers, paid for ships per dollar of the last year's EBITDA."""
    b, o, deals = bridge(), F["options_k"], F["fleet_deals"]
    ebitda = like_for_like()["total"]

    def at(p):
        shares = (F["shares_k"]["value"] + o["value"] * max(0, 1 - o["strike"] / p)) / 1000
        return (p * shares + b["net_debt"] - b["jv_book"] - b["other_assets"]) / ebitda

    a, s, d = deals["american_steamship"], deals["overseas_shipholding"], F["pool_deal"]
    step = pool_step_up()
    old_share_da = F["segment_da"]["ocean"]["9m26"] / (1 + step * 105 / 273)  # owned the extra share for 105 of 273 days
    pool_ebitda = (d["pro_forma_9m_net"] + step * old_share_da) * 12 / 9
    return {
        "american_steamship_2020": a["price"] / (a["segment_profit_2019"] - a["one_time_gain"] + a["interest"] + a["depreciation"]),
        "overseas_shipholding_2024": s["price"] / s["adjusted_ebitda_2023"],
        "pool_share_june_2026": d["price"] / pool_ebitda,
        "algoma_at_buy_price": at(A["buy_below"]), "algoma_at_base_case": at(value(A["scenarios"]["base"])["per_share"]),
        "algoma_at_price": at(F["price"]["value"]),
        # American Steamship and the pool share are before head office costs. This is Algoma on the same footing.
        "algoma_at_price_before_head_office": at(F["price"]["value"]) * ebitda / (ebitda - like_for_like()["corporate"]),
    }


def five_years():
    """Revenue, EBITDA, clean EPS, return on equity, net debt and price to book, 2021 to now."""
    rows = {}
    for y, v in F["five_years"].items():
        if y in ("_note", "source"):
            continue
        rev, ebitda, ltd, stb, cash = v
        px, eps, eq, sh, roe = F["history"][y]
        nd = (ltd + stb - cash) / 1000
        rows[y] = {"revenue": rev / 1000, "ebitda": ebitda / 1000, "eps": eps, "roe": roe, "net_debt": nd,
                   "net_debt_to_ebitda": nd / (ebitda / 1000), "pb": px / (eq / sh)}
    e, r, nd = clean_earnings(), F["revenue"], bridge()["net_debt"]
    average_equity = (F["balance_sheet"]["equity"] + F["equity_sep_30_2025"]["value"]) / 2  # the company's own method
    total = segment_ebitda()["company_reported"]
    rows["Sep 2026"] = {"revenue": trailing(r["fy25"], r["9m25"], r["9m26"]) / 1000, "ebitda": total, "eps": e["clean_eps"],
                        "roe": e["clean"] / average_equity * 100, "net_debt": nd, "net_debt_to_ebitda": nd / total,
                        "pb": price_history()["Dec 24, 2026"]["pb"]}
    return rows


def what_moves_it():
    """How far the base value moves for one change at a time (C$ a share)."""
    base = A["scenarios"]["base"]
    v = value(base)["per_share"]
    r = A["discount_rate"]
    return {"lakes_10m": value({**base, "dry_bulk": base["dry_bulk"] + 10})["per_share"] - v,
            "ocean_10m": value({**base, "ocean": base["ocean"] + 10})["per_share"] - v,
            "rate_half_point_lower": value(base, r=r - 0.005)["per_share"] - v,
            "rate_half_point_higher": value(base, r=r + 0.005)["per_share"] - v,
            "jv_tenth_of_book": bridge()["jv_book"] / 10 / bridge()["diluted_shares"]}


def solve(f, lo, hi, target):
    """Bisection. f must be monotonic between lo and hi."""
    rising = f(hi) > f(lo)
    for _ in range(200):
        mid = (lo + hi) / 2
        if (f(mid) < target) == rising:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def what_the_price_needs():
    p, base = F["price"]["value"], A["scenarios"]["base"]
    total = sum(base[k] for k in SEGMENTS)
    extra = solve(lambda x: value({**base, "dry_bulk": base["dry_bulk"] + x})["per_share"], -80, 200, p)
    return {"ebitda_needed": total + extra, "above_trailing": (total + extra) / segment_ebitda()["wholly_owned"] - 1,
            "above_like_for_like": (total + extra) / like_for_like()["total"] - 1, "above_base": extra,
            "dry_bulk_needed": base["dry_bulk"] + extra,
            "return_at_price": solve(lambda r: value(base, r=r)["per_share"], 0.05, 0.12, p)}


def canadian_fleet_at_market():
    """Back out what today's price pays for the 32 owned Canadian ships, marking the rest at book or deal value."""
    b, bs = bridge(), F["balance_sheet"]
    ev = F["price"]["value"] * b["diluted_shares"] + b["net_debt"]
    ocean = (bs["ocean_vessels_book"] + bs["pool_contract_book"]) / 1000
    d = F["pool_deal"]
    multiple = d["price"] / (d["pro_forma_9m_net"] * 12 / 9)  # untaxed and before group interest, so close to EV/EBIT
    ocean_da = d["ocean_da_q3_26"] * 4 / 1000
    ocean_ebit = A["scenarios"]["base"]["ocean"] - ocean_da
    stub = ev - b["jv_book"] - b["other_assets"] - ocean
    seg = segment_ebitda()
    can = seg["dry_bulk"] + seg["tankers"] + seg["corporate"]
    return {"ev": ev, "ocean_at_book": ocean, "ocean_deal_multiple": multiple, "ocean_at_deal_multiple": multiple * ocean_ebit,
            "canadian_fleet": stub, "x_ebitda": stub / can, "pct_of_replacement": stub / (F["company_replacement_value"]["canadian_fleet"] / 1000)}


def cash_history():
    rows = {}
    for y, v in F["cash_history"].items():
        if y in ("_note", "source"):
            continue
        op, inv, paid, received, fcf, div = v
        rows[y] = {"company_fcf": fcf / 1000, "after_ships": (op + inv - paid + received) / 1000, "dividends": div / 1000}
    return rows


def price_history():
    rows = {}
    for y, v in F["history"].items():
        if y == "_note":
            continue
        px, eps, eq, sh, roe = v
        rows[y] = {"pe": px / eps, "pb": px / (eq / sh), "roe": roe}
    b = F["balance_sheet"]
    book = (b["equity"] - b["special_dividend_paid_oct_2026"]) / F["shares_k"]["value"]
    rows["Dec 24, 2026"] = {"pe": clean_earnings()["pe_clean"], "pb": F["price"]["value"] / book, "book": book}
    return rows


def run():
    base = value(A["scenarios"]["base"])["per_share"]
    p, ke, div = F["price"]["value"], A["cost_of_equity"], A["next_dividend_12m"]
    target = base * (1 + ke) - div
    scenarios = {k: value(s) for k, s in A["scenarios"].items()}
    jv = F["joint_ventures"]
    jv_clean = trailing(*[jv["net_earnings"][k] + jv["ship_sales"][k] + jv["one_time"][k] for k in ("fy25", "9m25", "9m26")])
    return {
        "earnings": clean_earnings(), "everything_added_back": everything_added_back(), "ebitda": segment_ebitda(), "renewal": renewal_charge(), "bridge": bridge(),
        "scenarios": scenarios, "against_price": {k: s["per_share"] / p - 1 for k, s in scenarios.items()},
        "like_for_like": like_for_like(), "ocean": ocean_checks(), "multiples": fleet_multiples(),
        "five_years": five_years(), "what_moves_it": what_moves_it(),
        "jv_book_to_clean_earnings": F["balance_sheet"]["joint_ventures_book"] / jv_clean,
        "price_needs": what_the_price_needs(), "canadian_fleet": canadian_fleet_at_market(),
        "cash": cash_history(), "history": price_history(),
        "target_12m": target, "expected_return_12m": (target + div) / p - 1,
        "sensitivity": {f"{r:.3f}": {str(d): value({**A["scenarios"]["base"], "dry_bulk": d}, r=r)["per_share"]
                        for d in (80, 90, 100, 110, 120)} for r in (0.065, 0.070, 0.075, 0.080, 0.085)},
        "screen_after_q4": {str(q): screen_after_q4(q) for q in (0.60, 0.75, 0.90)},
    }


if __name__ == "__main__":
    out = run()
    (ROOT / "model" / "outputs.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
