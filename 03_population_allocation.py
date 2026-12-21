"""Cat population dynamics + budget allocation (Nine Lives Fund), v3.

Literature parameters (see stage reports for full citations):
- 1.4 litters/year, median 3 kittens/litter, 75% of kittens died or
  disappeared before 6 months: Nutter et al., JAVMA 2004;225:1399-1402
  (free-roaming cats, North Carolina; median litter size used as a
  conservative central value, labelled as such).
- Adult mortality 15%/year, kitten mortality 65% in a published TNR
  simulation: Animals 2025, 15, 3576. We use adult mortality 15% and the
  more conservative observed kitten survival (25% to 6 months) as the
  central scenario, with sensitivity ranges.
- Malaysia cat neutering: Bernama (2026-04-15) reports SPCA Selangor
  subsidised RM50/cat vs typically ~RM200/cat. This is the CLINIC price;
  cost is a parameter and a voucher price in production must be agreed
  with partner clinics.

v2 removes three v1 simplifications. ALL new parameters below are
EXPLICIT ASSUMPTIONS, not literature facts -- we have no Malaysian
trapping-cost dataset and will not invent one. They are exposed as
parameters, sensitivity-tested, and meant to be calibrated from
rescuer time/transport logs once the programme runs:

1. Trapping cost curve. The clinic price is not the all-in cost: the
   last trap-shy cats in a colony take repeat visits, bait and
   transport. Marginal cost of the spay that takes female coverage to
   c is  clinic_price + trap_extra_max_rm * c ** trap_exponent,
   defaults RM200 max extra, exponent 3. So at RM200 clinic price a
   spay costs ~RM225 at 50% coverage, ~RM284 at 75%, ~RM346 at 90%.
   The trapping extra is in ringgit, independent of the clinic
   subsidy (a subsidised clinic does not make cats easier to catch),
   which is why it matters proportionally more at RM50.
2. Coverage ceiling. One round can sterilise at most 90% of a
   colony's current females (coverage_ceiling=0.90, adjustable).
   100% in one round is not assumed achievable; because cats are
   discrete, small colonies effectively stop a little below 90%.
3. Immigration maintenance. New intact cats keep arriving. With
   maintain_coverage=True, each funded colony gets a maintenance round
   at the start of years 2 and 3 SIZED TO HOLD COVERAGE AGAINST THE
   INFLOW: expected spays = coverage reached x the previous year's
   female immigrants (target * 0.5 * immigrants_per_year, capped by
   intact females present). Spaying that share of newcomers is what
   keeps the sterilised share unchanged by immigration -- a 90%
   colony must catch ~90% of arriving females, a 30% colony 30% --
   so there is no artificial fixed cost or threshold cliff,
   charged at the trapping-curve price for the coverage the initial
   round reached. This is an expected-value effort level, not a claim
   that rescuers can identify which cat is the newcomer. Entering a
   high-immigration colony therefore carries a visible annual
   commitment, and the allocator can reserve it up front instead of
   pretending a one-off round stays done. Honest limit: inflow-sized
   maintenance does NOT restore coverage lost to kittens maturing
   inside a partly sterilised colony, so low-coverage colonies still
   erode; and immigrants arriving during year 3 fall outside the
   horizon -- maintenance need continues after it, which the product
   states.

Other explicit assumptions (unchanged from v1):
- 50% female kittens; females breed from the year after birth;
- density dependence: kitten survival scales down as colony size nears
  carrying capacity (compensatory survival), floored at 20% of central;
- immigrants are intact, half female; sterilised cats stay and die at
  the adult rate; males are tracked only inside total colony size;
- spaying females is the funded unit (males can be added later; female
  sterilisation is what directly averts litters).

Optimiser (v2): greedy by marginal benefit per marginal ringgit, under
a real budget constraint. Each candidate spay is re-simulated; its cost
is the trapping-curve price (plus, when maintenance is reserved, the
incremental maintenance cost it creates). Only affordable, under-ceiling
spays are considered; leftover money that cannot buy another spay is
reported as unspent, not silently rounded into cats. Greedy
benefit/cost is a heuristic for this knapsack-like problem, not a proof
of optimality -- it is kept because every voucher can be explained, and
it is benchmarked against spread-evenly and largest-first on the SAME
all-in cost basis.

v3 (stage 4A) changes what the optimiser is FOR, not the v2 costs:

1. Primary metric = SURVIVING KITTENS AVERTED (kittens that would have
   lived to 6 months), decided by the entrant. Births includes kittens
   that would not survive, and density dependence compensates some
   averted births, so v2's births default bought cheap early cats in
   dense colonies and flattered itself. Births averted and end
   population are still computed and reported for every allocation as
   secondary metrics, and `objective` stays switchable
   ("surviving_kittens" default / "births" / "end_population") so the
   notebook can show the trade-off instead of hiding it.
2. Abandonment-hotspot floor (policy, not a model fact). Measured, not
   assumed: under the surviving-kittens objective the unconstrained
   optimiser gives high-immigration colonies RM0 at the default
   RM5,000/RM200 even with maintenance OFF (it is worse than under
   births, which at least funded one hotspot) -- newcomers dilute
   coverage and dense colonies compensate survival, so efficiency
   alone abandons exactly the places abandonment is worst. The floor:
   a colony is a hotspot at >= 3.0 expected newcomers/year
   (hotspot_threshold_per_year; in the synthetic demo that sits in the
   natural gap between 2.7 and 3.2, median 2.4, selecting 7/18
   colonies with 37.3% of intact females and 64.6% of immigration --
   production must recalibrate the cut from registered colonies'
   actual inflow distribution, not import 3.0), and 25% of every pool
   is protected for hotspots (hotspot_floor_share). Implementation is
   reserve-and-release: 75% is allocated openly, the reserved quarter
   then buys the most effective hotspot spays until hotspots hold a
   quarter of the pool, and any reserve they do not need (they already
   won it openly, or are at the ceiling) is released back to the open
   pool. Whole cats are discrete, so the realised hotspot share can
   land a little under 25% when the next cat does not fit, or well
   over it when hotspots win openly; the actual share is always
   reported. Small-pool boundary: if the protected quarter cannot buy
   even one whole hotspot spay all-in, the floor does not activate at
   all and nothing is stranded (RM500 at RM200 clinic price; RM1,000
   when maintenance is also reserved) -- tiny pools should accumulate
   into a funding round rather than have their only voucher dictated.
   The floor protects hotspots AS A GROUP; within the group the model
   still picks the most effective colony first, so one round does not
   guarantee every hotspot colony a voucher (production needs
   rotation across rounds, stated on the site). An absolute
   newcomers/year cut also misses small colonies with high relative
   inflow; a relative-rate variant is a calibration question for real
   data. Default ON in the product, switchable, with its measured
   cost shown next to the switch. Because greedy is a heuristic, the
   floor version occasionally scores marginally ABOVE the
   unconstrained greedy; that is a heuristic artefact, reported as
   such, never sold as free fairness.
"""
import json
import math
from dataclasses import dataclass, asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd

from demo_colonies import make_colonies

HERE = Path(__file__).parent

@dataclass
class Params:
    litters_per_year: float = 1.4
    kittens_per_litter: float = 3.0
    kitten_survival: float = 0.25
    adult_mortality: float = 0.15
    female_share: float = 0.5
    cost_per_spay_rm: float = 200.0     # clinic price only
    horizon_years: int = 3
    coverage_ceiling: float = 0.90      # ASSUMPTION: max female coverage, one round
    trap_extra_max_rm: float = 200.0    # ASSUMPTION: trapping extra at 100% coverage
    trap_exponent: float = 3.0          # ASSUMPTION: how convex the trapping curve is
    maintain_coverage: bool = False     # reserve + simulate years 2-3 maintenance
    hotspot_floor: bool = True          # POLICY default: protected hotspot share
    hotspot_threshold_per_year: float = 3.0  # >= this many newcomers/yr = hotspot
    hotspot_floor_share: float = 0.25   # protected share of every pool

# Objective name -> index into simulate(). Primary metric first.
OBJECTIVES = {"surviving_kittens": 1, "births": 0, "end_population": 2}

def _objective_index(objective):
    return OBJECTIVES[objective] if isinstance(objective, str) else int(objective)

def _round(v, places=1):
    # Mirror JS Math.round exactly so Python/JS parity is not at the
    # mercy of Python's banker's rounding.
    f = 10 ** places
    return math.floor(v * f + 0.5) / f

def females(row):
    return row.intact_females + row.sterilised_females

def coverage(row, spays=0):
    f = females(row)
    return (row.sterilised_females + spays) / f if f else 0.0

def max_spays(row, p=Params()):
    """Most spays allowed in one round without exceeding the ceiling."""
    allowed = math.floor(p.coverage_ceiling * females(row) + 1e-9) - row.sterilised_females
    return int(max(0, min(row.intact_females, allowed)))

def unit_cost_at_coverage(c, p=Params()):
    return p.cost_per_spay_rm + p.trap_extra_max_rm * c ** p.trap_exponent

def initial_cost(row, spays, p=Params()):
    return sum(unit_cost_at_coverage(coverage(row, k + 1), p) for k in range(int(spays)))

def simulate(row, spays=0, p=Params()):
    """(births, surviving kittens, end total, maintenance spays,
    maintenance cost RM, end intact females, end sterilised females)."""
    spays = int(spays)
    intact_f = max(row.intact_females - spays, 0.0)
    sterilised = row.sterilised_females + min(spays, row.intact_females)
    others = row.cats_total - row.intact_females - row.sterilised_females  # males etc.
    target = coverage(row, spays) if spays > 0 else 0.0
    births_total = surviving_total = maint_spays = maint_cost = 0.0
    for t in range(p.horizon_years):
        if t > 0 and p.maintain_coverage and spays > 0:
            # Hold coverage against inflow: spay target-share of the
            # expected female immigrants of the previous year.
            need = min(intact_f, target * row.immigrants_per_year * 0.5)
            intact_f -= need; sterilised += need
            maint_spays += need
            maint_cost += need * unit_cost_at_coverage(target, p)
        total = intact_f + sterilised + others
        density = min(total / row.carrying_capacity, 1.0)
        survival = p.kitten_survival * max(1 - 0.8 * density, 0.2) / 0.6
        survival = min(survival, 0.60)
        births = intact_f * p.litters_per_year * p.kittens_per_litter
        surviving = births * survival
        births_total += births; surviving_total += surviving
        keep = 1 - p.adult_mortality
        intact_f = intact_f * keep + surviving * p.female_share + row.immigrants_per_year * 0.5
        sterilised *= keep
        others = others * keep + surviving * (1 - p.female_share) + row.immigrants_per_year * 0.5
    return (births_total, surviving_total, intact_f + sterilised + others,
            maint_spays, maint_cost, intact_f, sterilised)

def colony_cost(row, spays, p=Params()):
    """All-in cost: initial round + maintenance reserve if enabled."""
    return initial_cost(row, spays, p) + (simulate(row, spays, p)[4] if spays else 0.0)

def total_cost(df, alloc, p=Params()):
    return sum(colony_cost(r, int(a), p) for r, a in zip(df.itertuples(), alloc))

def _marginal_cost(row, alloc_i, p):
    return colony_cost(row, alloc_i + 1, p) - colony_cost(row, alloc_i, p)

def benefit(df, alloc, p=Params()):
    base = np.array([simulate(r, 0, p) for r in df.itertuples()], dtype=float)
    new = np.array([simulate(r, int(a), p) for r, a in zip(df.itertuples(), alloc)], dtype=float)
    return {
        "births_averted": _round(float((base[:, 0] - new[:, 0]).sum())),
        "surviving_kittens_averted": _round(float((base[:, 1] - new[:, 1]).sum())),
        "end_population_without": _round(float(base[:, 2].sum())),
        "end_population_with": _round(float(new[:, 2].sum())),
        "maintenance_spays_expected": _round(float(new[:, 3].sum())),
        "maintenance_cost_rm": _round(float(new[:, 4].sum()), 2),
        "end_intact_females_without": _round(float(base[:, 5].sum())),
        "end_intact_females_with": _round(float(new[:, 5].sum())),
    }

def _hotspot_idx(rows, p):
    return [i for i, r in enumerate(rows)
            if r.immigrants_per_year >= p.hotspot_threshold_per_year]

def hotspot_indices(df, p=Params()):
    return _hotspot_idx(list(df.itertuples()), p)

def _floor_active(rows, budget_rm, p):
    """The floor only applies when the protected slice can buy at least
    one whole hotspot spay all-in; below that the pool is too small to
    dictate and the reserve is not held back."""
    if not p.hotspot_floor or not budget_rm or p.hotspot_floor_share <= 0:
        return False
    first = [_marginal_cost(rows[i], 0, p) for i in _hotspot_idx(rows, p)
             if max_spays(rows[i], p) > 0]
    return bool(first) and p.hotspot_floor_share * budget_rm >= min(first) - 1e-9

def floor_active(df, budget_rm, p=Params()):
    return _floor_active(list(df.itertuples()), budget_rm, p)

def hotspot_summary(df, alloc, p=Params(), budget_rm=None):
    rows = list(df.itertuples()); hot = _hotspot_idx(rows, p)
    alloc = [int(a) for a in alloc]
    spend = sum(colony_cost(rows[i], alloc[i], p) for i in hot)
    f = sum(females(rows[i]) for i in hot)
    before = sum(rows[i].sterilised_females for i in hot)
    return {
        "threshold_per_year": p.hotspot_threshold_per_year,
        "colonies": len(hot),
        "colonies_funded": int(sum(1 for i in hot if alloc[i] > 0)),
        "spays": int(sum(alloc[i] for i in hot)),
        "spend_rm": _round(float(spend), 2),
        "share_of_budget_pct": (_round(100 * spend / budget_rm)
                                if budget_rm else None),
        "female_coverage_without_pct": _round(100 * before / f) if f else None,
        "female_coverage_pct": (_round(100 * (before + sum(alloc[i] for i in hot)) / f)
                                if f else None),
        "floor_active": bool(budget_rm) and _floor_active(rows, budget_rm, p),
    }

def summarise(df, alloc, p=Params(), budget_rm=None):
    alloc = [int(a) for a in alloc]
    init = sum(initial_cost(r, a, p) for r, a in zip(df.itertuples(), alloc))
    out = benefit(df, alloc, p)
    tot = init + out["maintenance_cost_rm"]
    out.update({
        "allocation": alloc,
        "spays_funded": int(sum(alloc)),
        "colonies_funded": int(sum(1 for a in alloc if a > 0)),
        "initial_cost_rm": _round(float(init), 2),
        "total_cost_rm": _round(float(tot), 2),
    })
    if budget_rm is not None:
        out["unspent_rm"] = _round(float(budget_rm - tot), 2)
    out["hotspot"] = hotspot_summary(df, alloc, p, budget_rm)
    return out

def _greedy_fill(rows, alloc, spent, limit_rm, p, objective,
                 allowed=None, stop=None):
    caps = [max_spays(r, p) for r in rows]
    while True:
        if stop is not None and stop(alloc):
            break
        best, best_ratio, best_cost = -1, -1.0, 0.0
        for i, r in enumerate(rows):
            if allowed is not None and i not in allowed:
                continue
            if alloc[i] >= caps[i]:
                continue
            c = _marginal_cost(r, alloc[i], p)
            if spent + c > limit_rm + 1e-9:
                continue
            gain = simulate(r, alloc[i], p)[objective] - simulate(r, alloc[i] + 1, p)[objective]
            ratio = gain / c if c > 0 else 0.0
            if ratio > best_ratio:
                best, best_ratio, best_cost = i, ratio, c
        if best < 0:
            break
        alloc[best] += 1; spent += best_cost
    return alloc, spent

def greedy(df, budget_rm, p=Params(), objective="surviving_kittens"):
    """Greedy marginal benefit per marginal all-in ringgit.

    Default objective is the shipped primary metric, surviving kittens
    averted; "births" / "end_population" (or simulate() indices) stay
    available for notebook comparisons. With p.hotspot_floor (product
    default) this is reserve-and-release: the open share is allocated
    first, the protected quarter then buys hotspot spays until hotspots
    hold their share of the pool, and any unneeded reserve is released.
    Inactive when the quarter cannot buy one whole hotspot spay."""
    rows = list(df.itertuples())
    obj = _objective_index(objective)
    alloc = np.zeros(len(df), int)
    if not _floor_active(rows, budget_rm, p):
        return _greedy_fill(rows, alloc, 0.0, budget_rm, p, obj)[0]
    hot = _hotspot_idx(rows, p)
    target = p.hotspot_floor_share * budget_rm
    alloc, spent = _greedy_fill(rows, alloc, 0.0, budget_rm - target, p, obj)
    def hotspots_hold_share(a):
        return sum(colony_cost(rows[i], int(a[i]), p) for i in hot) >= target - 1e-9
    alloc, spent = _greedy_fill(rows, alloc, spent, budget_rm, p, obj,
                                allowed=set(hot), stop=hotspots_hold_share)
    return _greedy_fill(rows, alloc, spent, budget_rm, p, obj)[0]

def spread(df, budget_rm, p=Params()):
    """Round-robin one spay per colony, same ceiling + all-in costs."""
    rows = list(df.itertuples())
    alloc = np.zeros(len(df), int)
    caps = [max_spays(r, p) for r in rows]
    spent, i, idle = 0.0, 0, 0
    while idle < len(df):
        j = i % len(df); i += 1
        if alloc[j] >= caps[j]:
            idle += 1; continue
        c = _marginal_cost(rows[j], alloc[j], p)
        if spent + c > budget_rm + 1e-9:
            idle += 1; continue
        alloc[j] += 1; spent += c; idle = 0
    return alloc

def largest_first(df, budget_rm, p=Params()):
    rows = list(df.itertuples())
    alloc = np.zeros(len(df), int)
    spent = 0.0
    # kind="stable": tied colony sizes keep index order, matching JS.
    for i in np.argsort(-df.cats_total.to_numpy(), kind="stable"):
        while alloc[i] < max_spays(rows[i], p):
            c = _marginal_cost(rows[i], alloc[i], p)
            if spent + c > budget_rm + 1e-9:
                break
            alloc[i] += 1; spent += c
    return alloc

if __name__ == "__main__":
    df = make_colonies()
    df.to_csv(HERE / "data/demo_colonies_synthetic.csv", index=False)
    rows = list(df.itertuples()); hot = hotspot_indices(df)
    results = {
        "version": "v3 surviving-kittens primary metric + hotspot floor "
                   "(on v2 trapping curve / ceiling / maintenance)",
        "primary_metric": "surviving_kittens_averted",
        "secondary_metrics": ["births_averted", "end_population_with"],
        "params": asdict(Params()), "colonies": len(df),
        "demo_cats": int(df.cats_total.sum()),
        "demo_intact_females": int(df.intact_females.sum()),
        "v1_results_file": "data/allocation_results_v1.json",
        "v2_results_file": "data/allocation_results_v2.json",
        "hotspot_definition": {
            "threshold_newcomers_per_year": Params().hotspot_threshold_per_year,
            "floor_share": Params().hotspot_floor_share,
            "floor_default_on": Params().hotspot_floor,
            "demo_immigrants_per_year_sorted":
                sorted(float(x) for x in df.immigrants_per_year),
            "demo_median_per_year": _round(float(df.immigrants_per_year.median()), 2),
            "demo_hotspot_colonies": [rows[i].name for i in hot],
            "demo_hotspot_share_of_colonies_pct": _round(100 * len(hot) / len(df)),
            "demo_hotspot_share_of_cats_pct":
                _round(100 * df.cats_total.iloc[hot].sum() / df.cats_total.sum()),
            "demo_hotspot_share_of_intact_females_pct":
                _round(100 * df.intact_females.iloc[hot].sum() / df.intact_females.sum()),
            "demo_hotspot_share_of_immigration_pct":
                _round(100 * df.immigrants_per_year.iloc[hot].sum()
                       / df.immigrants_per_year.sum()),
            "note": "3.0/yr sits in the demo's natural gap (2.7 to 3.2, median "
                    "2.4). It is a demo cut, not a Malaysian fact: production "
                    "must recalibrate from registered colonies' measured "
                    "inflow distribution and test a relative-rate variant.",
        },
        "scenarios": {}}
    scenario_defs = [
        ("RM5000_typical_RM200", 5000, 200, False),
        ("RM5000_subsidised_RM50", 5000, 50, False),
        ("RM1000_typical_RM200", 1000, 200, False),
        ("RM5000_typical_RM200_maintenance_reserved", 5000, 200, True),
        ("RM5000_subsidised_RM50_maintenance_reserved", 5000, 50, True),
        ("RM10000_typical_RM200", 10000, 200, False),
    ]
    for label, budget, cost, maint in scenario_defs:
        p = Params(cost_per_spay_rm=cost, maintain_coverage=maint)  # floor ON
        pu = replace(p, hotspot_floor=False)
        allocs = {"optimised_hotspot_floor": (greedy(df, budget, p), p),
                  "optimised_unconstrained": (greedy(df, budget, pu), pu),
                  "spread_evenly": (spread(df, budget, p), p),
                  "largest_first": (largest_first(df, budget, p), p)}
        results["scenarios"][label] = {
            "budget_rm": budget, "clinic_cost_per_spay_rm": cost,
            "maintain_coverage": maint,
            **{k: summarise(df, a, pp, budget) for k, (a, pp) in allocs.items()},
        }
        if label == "RM5000_typical_RM200":
            out = df.copy()
            out["is_hotspot"] = [i in hot for i in range(len(df))]
            out["spays_optimised_hotspot_floor"] = allocs["optimised_hotspot_floor"][0]
            out["spays_optimised_unconstrained"] = allocs["optimised_unconstrained"][0]
            out["max_spays_ceiling"] = [max_spays(r, p) for r in rows]
            out["initial_cost_rm"] = [_round(initial_cost(r, a, p), 2) for r, a
                                      in zip(rows, allocs["optimised_hotspot_floor"][0])]
            out.to_csv(HERE / "data/allocation_example.csv", index=False)

    # What the floor costs, measured across budgets / prices / maintenance.
    # Loss is on the primary metric, from the same rounded summaries the
    # site shows; a negative loss is the greedy heuristic, not free fairness.
    def compact(s):
        return {k: s[k] for k in ("surviving_kittens_averted", "births_averted",
                                  "end_population_with", "spays_funded",
                                  "colonies_funded", "total_cost_rm",
                                  "unspent_rm", "hotspot")}
    floor_cost = []
    for budget, cost, maint in [(500, 200, False), (1000, 200, False),
                                (1000, 200, True), (2000, 200, False),
                                (5000, 200, False), (5000, 200, True),
                                (5000, 50, False), (5000, 50, True),
                                (10000, 200, False), (10000, 200, True),
                                (10000, 50, True), (20000, 200, False),
                                (20000, 200, True), (20000, 50, False)]:
        p = Params(cost_per_spay_rm=cost, maintain_coverage=maint)
        pu = replace(p, hotspot_floor=False)
        u = summarise(df, greedy(df, budget, pu), pu, budget)
        f = summarise(df, greedy(df, budget, p), p, budget)
        loss = u["surviving_kittens_averted"] - f["surviving_kittens_averted"]
        floor_cost.append({
            "budget_rm": budget, "clinic_cost_per_spay_rm": cost,
            "maintain_coverage": maint, "floor_active": floor_active(df, budget, p),
            "unconstrained": compact(u), "hotspot_floor": compact(f),
            "primary_metric_loss": _round(loss),
            "primary_metric_loss_pct": (_round(100 * loss / u["surviving_kittens_averted"])
                                        if u["surviving_kittens_averted"] else None)})
    results["hotspot_floor_cost"] = floor_cost

    # Floor-share sensitivity at the default pool (0 = unconstrained).
    share_sens = {}
    for maint in (False, True):
        share_sens["maintenance_reserved" if maint else "one_off"] = {}
        for share in (0.0, 0.20, 0.25, 1 / 3):
            p = Params(maintain_coverage=maint, hotspot_floor=share > 0,
                       hotspot_floor_share=share or 0.25)
            share_sens["maintenance_reserved" if maint else "one_off"][
                f"share_{share:.3f}"] = summarise(df, greedy(df, 5000, p), p, 5000)
    results["hotspot_floor_share_sensitivity_RM5000_typical"] = share_sens

    # Rebound if the SAME one-off default (floor) RM5,000 allocation is not
    # maintained: as-is vs years 2-3 maintenance on top (extra money).
    p0 = Params(); p1 = Params(maintain_coverage=True)
    a0 = greedy(df, 5000, p0)
    results["rebound_RM5000_typical_oneoff_allocation"] = {
        "without_maintenance": summarise(df, a0, p0, 5000),
        "same_allocation_plus_maintenance": summarise(df, a0, p1),
        "note": "same initial cats; maintenance is extra money on top, "
                "so this isolates rebound. The *_maintenance_reserved "
                "scenarios instead fit maintenance inside the budget.",
    }

    # Sensitivity: RM5,000 typical, one-off, allocation re-solved each time.
    # Primary metric first in the report; births kept in every summary.
    sens = {}
    for name, kw in [("central", {}),
                    ("low_fertility_1.0_litters", {"litters_per_year": 1.0}),
                    ("high_fertility_2.0_litters", {"litters_per_year": 2.0}),
                    ("kitten_survival_0.15", {"kitten_survival": 0.15}),
                    ("kitten_survival_0.35", {"kitten_survival": 0.35}),
                    ("adult_mortality_0.25", {"adult_mortality": 0.25}),
                    ("trapping_extra_RM0_v1_costs", {"trap_extra_max_rm": 0.0}),
                    ("trapping_extra_RM100", {"trap_extra_max_rm": 100.0}),
                    ("trapping_extra_RM400", {"trap_extra_max_rm": 400.0}),
                    ("ceiling_0.80", {"coverage_ceiling": 0.80}),
                    ("ceiling_1.00_no_ceiling", {"coverage_ceiling": 1.0})]:
        p = Params(**kw); pu = replace(p, hotspot_floor=False)
        sens[name] = {"optimised_hotspot_floor": summarise(df, greedy(df, 5000, p), p, 5000),
                      "optimised_unconstrained": summarise(df, greedy(df, 5000, pu), pu, 5000),
                      "spread_evenly": summarise(df, spread(df, 5000, p), p, 5000)}
    results["sensitivity_RM5000_typical"] = sens

    # Colony-level rebound where immigration actually bites: demo colony B
    # (3.7 newcomers/yr) taken to the ceiling, with vs without maintenance.
    rB = rows[1]; aB = max_spays(rB, Params())
    def colony_view(r, a, p):
        s = simulate(r, a, p)
        return {"births_3y": _round(s[0]), "surviving_kittens_3y": _round(s[1]),
                "end_population": _round(s[2]),
                "maintenance_spays": _round(s[3]), "maintenance_cost_rm": _round(s[4], 2),
                "end_intact_females": _round(s[5]),
                "end_female_coverage_pct": _round(100 * s[6] / (s[5] + s[6]))}
    results["rebound_example_colony_B"] = {
        "colony": rB.name, "immigrants_per_year": float(rB.immigrants_per_year),
        "spays_to_ceiling": aB, "coverage_pct": _round(100 * coverage(rB, aB)),
        "initial_cost_rm": _round(initial_cost(rB, aB, Params()), 2),
        "unfunded": colony_view(rB, 0, Params()),
        "one_off": colony_view(rB, aB, Params()),
        "maintained": colony_view(rB, aB, Params(maintain_coverage=True)),
    }
    # Objective comparison (unconstrained, same central basis): surviving
    # kittens is shipped; births/end-population stay visible, not hidden.
    pu = Params(hotspot_floor=False)
    results["objective_comparison_RM5000_typical_unconstrained"] = {
        name: summarise(df, greedy(df, 5000, pu, objective=name), pu, 5000)
        for name in ("surviving_kittens", "births", "end_population")}

    # Full sweep on the primary metric: does optimising ever lose to the
    # baselines, and how big can the floor's cost get? The floor losing to
    # the UNCONSTRAINED optimiser is the expected policy cost, counted
    # separately from losing to spread-evenly.
    sweep, worst = [], []
    for maint in (False, True):
        for cost in (200, 50):
            for budget in range(0, 20001, 250):
                p = Params(cost_per_spay_rm=cost, maintain_coverage=maint)
                pu = replace(p, hotspot_floor=False)
                vals = [summarise(df, a, pp, budget)["surviving_kittens_averted"]
                        for a, pp in ((greedy(df, budget, pu), pu),
                                      (greedy(df, budget, p), p),
                                      (spread(df, budget, p), p),
                                      (largest_first(df, budget, p), p))]
                sweep.append((maint, cost, budget, *vals, floor_active(df, budget, p)))
    def count(cond):
        return int(sum(1 for r in sweep if cond(r)))
    active = [r for r in sweep if r[7] and r[3] > 0]
    by_pct = max(active, key=lambda r: (r[3] - r[4]) / r[3])
    by_abs = max(active, key=lambda r: r[3] - r[4])
    def sweep_view(r):
        return {"maintain_coverage": r[0], "clinic_cost_per_spay_rm": r[1],
                "budget_rm": r[2], "unconstrained": r[3], "hotspot_floor": r[4],
                "spread_evenly": r[5], "largest_first": r[6],
                "floor_loss": _round(r[3] - r[4]),
                "floor_loss_pct": _round(100 * (r[3] - r[4]) / r[3]) if r[3] else None}
    results["sweep_primary_metric"] = {
        "grid": "budget RM0-20,000 step 250 x clinic RM200/RM50 x maintenance off/on",
        "combinations": len(sweep),
        "floor_active_combinations": count(lambda r: r[7]),
        "unconstrained_below_spread_evenly": count(lambda r: r[3] < r[5] - 1e-9),
        "unconstrained_below_largest_first": count(lambda r: r[3] < r[6] - 1e-9),
        "hotspot_floor_below_spread_evenly": count(lambda r: r[4] < r[5] - 1e-9),
        "hotspot_floor_below_largest_first": count(lambda r: r[4] < r[6] - 1e-9),
        "hotspot_floor_below_unconstrained_expected_cost":
            count(lambda r: r[4] < r[3] - 1e-9),
        "hotspot_floor_above_unconstrained_greedy_artefact":
            count(lambda r: r[4] > r[3] + 1e-9),
        "worst_floor_loss_pct": sweep_view(by_pct),
        "worst_floor_loss_absolute": sweep_view(by_abs),
        "note": "surviving kittens averted, rounded summaries. Greedy is a "
                "heuristic: the floor version sometimes beating unconstrained "
                "greedy proves neither is a proven optimum.",
    }

    (HERE / "data/allocation_results.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps({k: results[k] for k in
                      ("version", "hotspot_definition", "sweep_primary_metric")},
                     indent=2))
    print("wrote data/allocation_results.json")
