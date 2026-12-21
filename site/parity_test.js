// JS vs Python parity v3: expected values from data/allocation_results.json
// (03_population_allocation.py run). Full summaries compared — surviving
// kittens (primary), births, end population, maintenance, allocation,
// all-in costs, hotspot spend/share/coverage.
const M = require("./model.js"); const df = M.COLONIES;
let fail = 0, n = 0;
function check(name, got, exp) {
  n++;
  const ok = JSON.stringify(got) === JSON.stringify(exp);
  console.log((ok?"PASS":"FAIL")+" "+name+(ok?"":"  JS="+JSON.stringify(got)+"  Python="+JSON.stringify(exp)));
  if (!ok) fail++;
}
const py = require("../data/allocation_results.json");
const noFloor = p => M.params(Object.assign({}, p, {hotspot_floor:false}));
for (const [label,budget,cost,maint] of [
    ["RM5000_typical_RM200",5000,200,false],
    ["RM5000_subsidised_RM50",5000,50,false],
    ["RM1000_typical_RM200",1000,200,false],
    ["RM5000_typical_RM200_maintenance_reserved",5000,200,true],
    ["RM5000_subsidised_RM50_maintenance_reserved",5000,50,true],
    ["RM10000_typical_RM200",10000,200,false]]) {
  const p = M.params({cost_per_spay_rm:cost, maintain_coverage:maint}), pu = noFloor(p);
  check(label+" floor (product default)", M.summarise(df,M.greedy(df,budget,p),p,budget), py.scenarios[label].optimised_hotspot_floor);
  check(label+" unconstrained", M.summarise(df,M.greedy(df,budget,pu),pu,budget), py.scenarios[label].optimised_unconstrained);
  check(label+" spread", M.summarise(df,M.spread(df,budget,p),p,budget), py.scenarios[label].spread_evenly);
  check(label+" largest_first(stable)", M.summarise(df,M.largestFirst(df,budget,p),p,budget), py.scenarios[label].largest_first);
}
// Floor cost table: every budget/price/maintenance row, both allocations.
const compact = s => { const o={}; for (const k of ["surviving_kittens_averted","births_averted",
  "end_population_with","spays_funded","colonies_funded","total_cost_rm","unspent_rm","hotspot"]) o[k]=s[k]; return o; };
for (const row of py.hotspot_floor_cost) {
  const p = M.params({cost_per_spay_rm:row.clinic_cost_per_spay_rm, maintain_coverage:row.maintain_coverage}), pu = noFloor(p);
  check(`floor cost RM${row.budget_rm}/${row.clinic_cost_per_spay_rm} maint=${row.maintain_coverage}`,
    [M.floorActive(df,row.budget_rm,p),
     compact(M.summarise(df,M.greedy(df,row.budget_rm,pu),pu,row.budget_rm)),
     compact(M.summarise(df,M.greedy(df,row.budget_rm,p),p,row.budget_rm))],
    [row.floor_active, row.unconstrained, row.hotspot_floor]);
}
for (const [k,maint] of [["one_off",false],["maintenance_reserved",true]])
  for (const share of [0,0.20,0.25,1/3]) {
    const p = M.params({maintain_coverage:maint, hotspot_floor:share>0, hotspot_floor_share:share||0.25});
    check(`floor share ${k} ${share.toFixed(3)}`, M.summarise(df,M.greedy(df,5000,p),p,5000),
      py.hotspot_floor_share_sensitivity_RM5000_typical[k]["share_"+share.toFixed(3)]);
  }
const sens = {central:{}, "low_fertility_1.0_litters":{litters_per_year:1.0},
  "high_fertility_2.0_litters":{litters_per_year:2.0}, "kitten_survival_0.15":{kitten_survival:0.15},
  "kitten_survival_0.35":{kitten_survival:0.35}, "adult_mortality_0.25":{adult_mortality:0.25},
  "trapping_extra_RM0_v1_costs":{trap_extra_max_rm:0}, "trapping_extra_RM100":{trap_extra_max_rm:100},
  "trapping_extra_RM400":{trap_extra_max_rm:400}, "ceiling_0.80":{coverage_ceiling:0.80},
  "ceiling_1.00_no_ceiling":{coverage_ceiling:1.0}};
for (const [k,kw] of Object.entries(sens)) { const p=M.params(kw), pu=noFloor(p);
  check("sensitivity "+k+" floor", M.summarise(df,M.greedy(df,5000,p),p,5000), py.sensitivity_RM5000_typical[k].optimised_hotspot_floor);
  check("sensitivity "+k+" unconstrained", M.summarise(df,M.greedy(df,5000,pu),pu,5000), py.sensitivity_RM5000_typical[k].optimised_unconstrained);
  check("sensitivity "+k+" spread", M.summarise(df,M.spread(df,5000,p),p,5000), py.sensitivity_RM5000_typical[k].spread_evenly); }
// Rebound: same one-off default allocation, without vs plus maintenance.
const a0 = M.greedy(df,5000,M.PARAMS), p1 = M.params({maintain_coverage:true});
check("rebound without", M.summarise(df,a0,M.PARAMS,5000), py.rebound_RM5000_typical_oneoff_allocation.without_maintenance);
check("rebound plus maintenance", M.summarise(df,a0,p1), py.rebound_RM5000_typical_oneoff_allocation.same_allocation_plus_maintenance);
// Objective comparison (unconstrained); default must equal surviving kittens.
const pu0 = noFloor(M.PARAMS);
for (const k of ["surviving_kittens","births","end_population"])
  check("objective "+k, M.summarise(df,M.greedy(df,5000,pu0,k),pu0,5000),
    py.objective_comparison_RM5000_typical_unconstrained[k]);
check("default objective is surviving kittens", M.greedy(df,5000,pu0),
  py.objective_comparison_RM5000_typical_unconstrained.surviving_kittens.allocation);
// Hotspot definition + small-pool boundaries + ceiling/curve spot checks.
check("hotspot colonies", M.hotspotIndices(df,M.PARAMS).map(i=>df[i].name), py.hotspot_definition.demo_hotspot_colonies);
check("floor inactive RM500/RM200 (quarter buys no whole spay)", M.floorActive(df,500,M.PARAMS), false);
check("floor inactive RM1000/RM200 with maintenance", M.floorActive(df,1000,p1), false);
check("floor active RM1000/RM200 one-off", M.floorActive(df,1000,M.PARAMS), true);
check("floor off = unconstrained", M.greedy(df,5000,pu0), py.scenarios.RM5000_typical_RM200.optimised_unconstrained.allocation);
check("ceiling colony B max spays", M.maxSpays(df[1],M.PARAMS), py.rebound_example_colony_B.spays_to_ceiling);
check("unit cost 50/75/90% RM200 clinic",
  [0.5,0.75,0.9].map(c=>Math.round(M.unitCostAtCoverage(c,M.PARAMS))), [225,284,346]);
check("fertility interval RM5000 (surviving first)", M.fertilityInterval(df,5000,M.PARAMS),
  {surviving_kittens:[py.sensitivity_RM5000_typical["low_fertility_1.0_litters"].optimised_hotspot_floor.surviving_kittens_averted,
                      py.sensitivity_RM5000_typical["high_fertility_2.0_litters"].optimised_hotspot_floor.surviving_kittens_averted],
   births:[py.sensitivity_RM5000_typical["low_fertility_1.0_litters"].optimised_hotspot_floor.births_averted,
           py.sensitivity_RM5000_typical["high_fertility_2.0_litters"].optimised_hotspot_floor.births_averted]});
console.log("default alloc RM5000/RM200 v3 (surviving + floor):", a0.join(","));
console.log(fail? fail+" of "+n+" FAILURES" : "ALL "+n+" PARITY CHECKS PASS"); process.exit(fail?1:0);
