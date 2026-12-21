// Nine Lives Fund — population model + budget allocator v3 (JS port).
// Ported 1:1 from 03_population_allocation.py; parity tested in parity_test.js.
// Literature parameters: Nutter et al. JAVMA 2004 (1.4 litters/yr, median 3
// kittens, 25% kitten survival to 6 months); adult mortality 15%/yr
// (Animals 2025, 15, 3576); clinic price RM200/RM50 (Bernama, 15 Apr 2026).
// v2 ASSUMPTIONS (not literature facts — no Malaysian trapping-cost data
// exists yet, so these are parameters to calibrate, sensitivity-tested in
// Python): trapping extra = RM200 x coverage^3 on top of the clinic price;
// one round reaches at most 90% of a colony's females; optional immigration
// maintenance in years 2-3 sized to hold coverage against the inflow
// (coverage x expected female immigrants). v3: primary metric is
// SURVIVING KITTENS AVERTED (births + end population kept as secondary
// metrics, objective switchable), plus an abandonment-hotspot floor —
// colonies with >=3.0 newcomers/year get a protected 25% of every pool
// (reserve-and-release, default on, inactive when the quarter cannot buy
// one whole hotspot spay). The cut is a demo calibration, not a Malaysian
// fact. See the model page and 03_population_allocation.py for the full
// rationale and measured costs.
(function (root) {
  "use strict";
  var PARAMS = {
    litters_per_year: 1.4, kittens_per_litter: 3.0, kitten_survival: 0.25,
    adult_mortality: 0.15, female_share: 0.5, cost_per_spay_rm: 200.0, horizon_years: 3,
    coverage_ceiling: 0.90, trap_extra_max_rm: 200.0, trap_exponent: 3.0,
    maintain_coverage: false,
    hotspot_floor: true, hotspot_threshold_per_year: 3.0, hotspot_floor_share: 0.25
  };
  var OBJECTIVES = { surviving_kittens: 1, births: 0, end_population: 2 };
  function objectiveIndex(o) { return typeof o === "string" ? OBJECTIVES[o] : o | 0; }
  // SYNTHETIC DEMO colonies (seed 20261221) — fictional, abstract x/y grid,
  // NOT Malaysian field data. In production these rows come from rescuers.
  var COLONIES = [
    ["DEMO-01","Demo colony A",90.0,56.0,41,17,2,62,2.7],["DEMO-02","Demo colony B",57.0,8.8,39,17,2,54,3.7],
    ["DEMO-03","Demo colony C",19.1,91.1,26,9,3,30,0.0],["DEMO-04","Demo colony D",34.5,82.8,14,6,1,32,1.8],
    ["DEMO-05","Demo colony E",37.4,63.6,41,17,4,58,2.6],["DEMO-06","Demo colony F",0.2,68.3,37,14,2,46,3.6],
    ["DEMO-07","Demo colony G",55.9,77.9,30,10,3,47,3.7],["DEMO-08","Demo colony H",14.2,15.5,15,8,0,33,1.1],
    ["DEMO-09","Demo colony I",73.1,93.7,33,16,2,49,0.6],["DEMO-10","Demo colony J",26.2,42.7,10,4,1,21,3.2],
    ["DEMO-11","Demo colony K",24.8,23.6,10,5,0,14,3.2],["DEMO-12","Demo colony L",46.7,8.7,36,17,1,69,0.1],
    ["DEMO-13","Demo colony M",68.2,44.1,9,3,1,18,2.2],["DEMO-14","Demo colony N",85.8,25.9,38,21,0,73,1.1],
    ["DEMO-15","Demo colony O",76.4,89.2,37,20,1,59,0.7],["DEMO-16","Demo colony P",94.4,22.5,20,9,0,43,0.2],
    ["DEMO-17","Demo colony Q",90.6,6.6,42,17,3,80,3.2],["DEMO-18","Demo colony R",19.0,60.5,42,18,1,54,3.3]
  ].map(function (r) { return { colony_id:r[0], name:r[1], x:r[2], y:r[3], cats_total:r[4],
    intact_females:r[5], sterilised_females:r[6], carrying_capacity:r[7], immigrants_per_year:r[8] }; });


  function params(over) { var p = Object.assign({}, PARAMS); return Object.assign(p, over || {}); }
  function roundTo(v, places) { var f = Math.pow(10, places === undefined ? 1 : places);
    return Math.floor(v * f + 0.5) / f; }
  function females(row) { return row.intact_females + row.sterilised_females; }
  function coverage(row, spays) { var f = females(row);
    return f ? (row.sterilised_females + (spays || 0)) / f : 0.0; }
  function maxSpays(row, p) { p = p || PARAMS;
    var allowed = Math.floor(p.coverage_ceiling * females(row) + 1e-9) - row.sterilised_females;
    return Math.max(0, Math.min(row.intact_females, allowed)); }
  function unitCostAtCoverage(c, p) { p = p || PARAMS;
    return p.cost_per_spay_rm + p.trap_extra_max_rm * Math.pow(c, p.trap_exponent); }
  function initialCost(row, spays, p) { p = p || PARAMS; var s = 0;
    for (var k = 0; k < spays; k++) s += unitCostAtCoverage(coverage(row, k + 1), p);
    return s; }

  // Returns [births, surviving kittens, end total, maintenance spays,
  // maintenance cost RM, end intact females, end sterilised females].
  function simulate(row, spays, p) {
    spays = (spays || 0) | 0; p = p || PARAMS;
    var intact_f = Math.max(row.intact_females - spays, 0.0);
    var sterilised = row.sterilised_females + Math.min(spays, row.intact_females);
    var others = row.cats_total - row.intact_females - row.sterilised_females;
    var target = spays > 0 ? coverage(row, spays) : 0.0;
    var births_total = 0.0, surviving_total = 0.0, maint_spays = 0.0, maint_cost = 0.0;
    for (var t = 0; t < p.horizon_years; t++) {
      if (t > 0 && p.maintain_coverage && spays > 0) {
        // Hold coverage against inflow: spay target-share of the expected
        // female immigrants of the previous year.
        var need = Math.min(intact_f, target * row.immigrants_per_year * 0.5);
        intact_f -= need; sterilised += need; maint_spays += need;
        maint_cost += need * unitCostAtCoverage(target, p);
      }
      var total = intact_f + sterilised + others;
      var density = Math.min(total / row.carrying_capacity, 1.0);
      var survival = p.kitten_survival * Math.max(1 - 0.8 * density, 0.2) / 0.6;
      survival = Math.min(survival, 0.60);
      var births = intact_f * p.litters_per_year * p.kittens_per_litter;
      var surviving = births * survival;
      births_total += births; surviving_total += surviving;
      var keep = 1 - p.adult_mortality;
      intact_f = intact_f * keep + surviving * p.female_share + row.immigrants_per_year * 0.5;
      sterilised *= keep;
      others = others * keep + surviving * (1 - p.female_share) + row.immigrants_per_year * 0.5;
    }
    return [births_total, surviving_total, intact_f + sterilised + others,
            maint_spays, maint_cost, intact_f, sterilised];
  }
  function colonyCost(row, spays, p) { p = p || PARAMS;
    return initialCost(row, spays, p) + (spays ? simulate(row, spays, p)[4] : 0.0); }
  function totalCost(df, alloc, p) { return df.reduce(function (s, r, i) {
    return s + colonyCost(r, alloc[i] | 0, p); }, 0.0); }
  function marginalCost(row, alloc_i, p) {
    return colonyCost(row, alloc_i + 1, p) - colonyCost(row, alloc_i, p); }
  function benefit(df, alloc, p) {
    p = p || PARAMS; var b = [0,0,0,0,0,0,0], n = [0,0,0,0,0,0,0];
    df.forEach(function (r, i) { var s = simulate(r, 0, p), t = simulate(r, alloc[i] | 0, p);
      for (var k = 0; k < 7; k++) { b[k] += s[k]; n[k] += t[k]; } });
    return { births_averted: roundTo(b[0]-n[0]), surviving_kittens_averted: roundTo(b[1]-n[1]),
             end_population_without: roundTo(b[2]), end_population_with: roundTo(n[2]),
             maintenance_spays_expected: roundTo(n[3]), maintenance_cost_rm: roundTo(n[4], 2),
             end_intact_females_without: roundTo(b[5]), end_intact_females_with: roundTo(n[5]) };
  }
  function hotspotIndices(df, p) { p = p || PARAMS;
    return df.map(function (_, i) { return i; })
      .filter(function (i) { return df[i].immigrants_per_year >= p.hotspot_threshold_per_year; }); }
  function floorActive(df, budget_rm, p) { p = p || PARAMS;
    // Only when the protected slice can buy one whole hotspot spay all-in;
    // below that the pool is too small to dictate and nothing is held back.
    if (!p.hotspot_floor || !budget_rm || p.hotspot_floor_share <= 0) return false;
    var first = hotspotIndices(df, p).filter(function (i) { return maxSpays(df[i], p) > 0; })
      .map(function (i) { return marginalCost(df[i], 0, p); });
    return first.length > 0 && p.hotspot_floor_share * budget_rm >= Math.min.apply(null, first) - 1e-9; }
  function hotspotSummary(df, alloc, p, budget_rm) { p = p || PARAMS;
    var hot = hotspotIndices(df, p);
    alloc = alloc.map(function (a) { return a | 0; });
    var spend = hot.reduce(function (s, i) { return s + colonyCost(df[i], alloc[i], p); }, 0.0);
    var f = hot.reduce(function (s, i) { return s + females(df[i]); }, 0);
    var before = hot.reduce(function (s, i) { return s + df[i].sterilised_females; }, 0);
    var spays = hot.reduce(function (s, i) { return s + alloc[i]; }, 0);
    return { threshold_per_year: p.hotspot_threshold_per_year, colonies: hot.length,
      colonies_funded: hot.filter(function (i) { return alloc[i] > 0; }).length,
      spays: spays, spend_rm: roundTo(spend, 2),
      share_of_budget_pct: budget_rm ? roundTo(100 * spend / budget_rm) : null,
      female_coverage_without_pct: f ? roundTo(100 * before / f) : null,
      female_coverage_pct: f ? roundTo(100 * (before + spays) / f) : null,
      floor_active: !!budget_rm && floorActive(df, budget_rm, p) }; }
  function summarise(df, alloc, p, budget_rm) {
    p = p || PARAMS; alloc = alloc.map(function (a) { return a | 0; });
    var init = df.reduce(function (s, r, i) { return s + initialCost(r, alloc[i], p); }, 0.0);
    var out = benefit(df, alloc, p), tot = init + out.maintenance_cost_rm;
    out.allocation = alloc;
    out.spays_funded = alloc.reduce(function (a, b) { return a + b; }, 0);
    out.colonies_funded = alloc.filter(function (a) { return a > 0; }).length;
    out.initial_cost_rm = roundTo(init, 2); out.total_cost_rm = roundTo(tot, 2);
    if (budget_rm !== undefined && budget_rm !== null) out.unspent_rm = roundTo(budget_rm - tot, 2);
    out.hotspot = hotspotSummary(df, alloc, p, budget_rm);
    return out;
  }
  function greedyFill(df, alloc, spent, limit_rm, p, objective, allowed, stop) {
    var caps = df.map(function (r) { return maxSpays(r, p); });
    while (true) {
      if (stop && stop(alloc)) break;
      var best = -1, bestRatio = -1.0, bestCost = 0.0;
      df.forEach(function (r, i) {
        if (allowed && allowed.indexOf(i) < 0) return;
        if (alloc[i] >= caps[i]) return;
        var c = marginalCost(r, alloc[i], p);
        if (spent + c > limit_rm + 1e-9) return;
        var gain = simulate(r, alloc[i], p)[objective] - simulate(r, alloc[i] + 1, p)[objective];
        var ratio = c > 0 ? gain / c : 0.0;
        if (ratio > bestRatio) { best = i; bestRatio = ratio; bestCost = c; } });
      if (best < 0) break;
      alloc[best] += 1; spent += bestCost;
    }
    return [alloc, spent];
  }
  // Greedy marginal benefit per marginal all-in ringgit, real budget.
  // Default objective: surviving kittens averted (primary metric);
  // "births" / "end_population" stay available. With p.hotspot_floor
  // (default) this is reserve-and-release: open share first, protected
  // quarter buys hotspot spays until hotspots hold their share, unneeded
  // reserve released. Inactive when the quarter cannot buy one whole
  // hotspot spay.
  function greedy(df, budget_rm, p, objective) {
    p = p || PARAMS;
    var obj = objectiveIndex(objective === undefined ? "surviving_kittens" : objective);
    var alloc = df.map(function () { return 0; });
    if (!floorActive(df, budget_rm, p)) return greedyFill(df, alloc, 0.0, budget_rm, p, obj)[0];
    var hot = hotspotIndices(df, p), target = p.hotspot_floor_share * budget_rm;
    var r = greedyFill(df, alloc, 0.0, budget_rm - target, p, obj);
    r = greedyFill(df, r[0], r[1], budget_rm, p, obj, hot, function (a) {
      return hot.reduce(function (s, i) { return s + colonyCost(df[i], a[i], p); }, 0.0) >= target - 1e-9; });
    return greedyFill(df, r[0], r[1], budget_rm, p, obj)[0];
  }
  function spread(df, budget_rm, p) {
    p = p || PARAMS;
    var alloc = df.map(function () { return 0; });
    var caps = df.map(function (r) { return maxSpays(r, p); });
    var spent = 0.0, i = 0, idle = 0;
    while (idle < df.length) {
      var j = i % df.length; i += 1;
      if (alloc[j] >= caps[j]) { idle += 1; continue; }
      var c = marginalCost(df[j], alloc[j], p);
      if (spent + c > budget_rm + 1e-9) { idle += 1; continue; }
      alloc[j] += 1; spent += c; idle = 0;
    }
    return alloc;
  }
  function largestFirst(df, budget_rm, p) {
    p = p || PARAMS;
    var alloc = df.map(function () { return 0; }), spent = 0.0;
    // Stable largest-first (ties by index); Python uses kind="stable".
    var order = df.map(function (_, i) { return i; })
      .sort(function (a, b) { return df[b].cats_total - df[a].cats_total || a - b; });
    order.forEach(function (i) {
      while (alloc[i] < maxSpays(df[i], p)) {
        var c = marginalCost(df[i], alloc[i], p);
        if (spent + c > budget_rm + 1e-9) break;
        alloc[i] += 1; spent += c;
      } });
    return alloc;
  }
  // Uncertainty interval: re-solve at low/high fertility (1.0 / 2.0 litters
  // per year), same budget, costs and floor setting as the Python
  // sensitivity analysis. Primary metric first, births kept alongside.
  function fertilityInterval(df, budget_rm, p) {
    var lo = params(Object.assign({}, p, {litters_per_year: 1.0}));
    var hi = params(Object.assign({}, p, {litters_per_year: 2.0}));
    var a = benefit(df, greedy(df, budget_rm, lo), lo);
    var b = benefit(df, greedy(df, budget_rm, hi), hi);
    return { surviving_kittens: [a.surviving_kittens_averted, b.surviving_kittens_averted],
             births: [a.births_averted, b.births_averted] };
  }
  // Expected yearly immigration-maintenance need for one funded colony:
  // spays/year to hold its coverage against inflow, and what they cost.
  function maintenancePerYear(row, spays, p) {
    p = p || PARAMS;
    if (!spays) return { spays: 0, cost_rm: 0 };
    var c = coverage(row, spays), n = c * row.immigrants_per_year * 0.5;
    return { spays: n, cost_rm: n * unitCostAtCoverage(c, p) };
  }
  var api = { PARAMS: PARAMS, COLONIES: COLONIES, params: params, simulate: simulate,
              benefit: benefit, summarise: summarise, greedy: greedy, spread: spread,
              largestFirst: largestFirst, fertilityInterval: fertilityInterval,
              OBJECTIVES: OBJECTIVES, hotspotIndices: hotspotIndices,
              floorActive: floorActive, hotspotSummary: hotspotSummary,
              coverage: coverage, maxSpays: maxSpays, females: females,
              unitCostAtCoverage: unitCostAtCoverage, initialCost: initialCost,
              colonyCost: colonyCost, totalCost: totalCost, marginalCost: marginalCost,
              maintenancePerYear: maintenancePerYear };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.NineLives = api;
})(typeof window !== "undefined" ? window : globalThis);
