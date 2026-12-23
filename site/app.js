"use strict";
const M = window.NineLives;
let colonies = JSON.parse(JSON.stringify(M.COLONIES));
let cost = 200, selected = null, current = null, citySeed = null; // null = fixed demo city

// Fresh synthetic city: same aggregate distributions as the demo generator
// (demo_colonies.py) — 18 colonies; 8-45 cats; female share 0.42-0.58;
// already-sterilised females 0 to under a third of females; carrying
// capacity 1.15-2.4x colony size; 0-4 newcomers/year; abstract 0-100 grid.
// Seeded PRNG so a generated city is reproducible from its shown seed.
// Synthetic throughout: not real places, colonies or field data.
function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a = (a + 0x6D2B79F5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
function generateSyntheticCity(seed) {
  const rnd = mulberry32(seed), out = [];
  for (let i = 0; i < 18; i++) {
    const total = 8 + Math.floor(rnd() * 38);               // 8-45 cats
    const females = Math.max(2, Math.round(total * (0.42 + rnd() * 0.16)));
    const already = Math.floor(rnd() * Math.max(2, Math.floor(females / 3)));
    out.push({
      colony_id: "SYN-" + String(i + 1).padStart(2, "0"),
      name: "Synthetic colony " + String.fromCharCode(65 + i),
      x: Math.round(rnd() * 1000) / 10, y: Math.round(rnd() * 1000) / 10,
      cats_total: total, intact_females: females - already,
      sterilised_females: already,
      carrying_capacity: Math.round(total * (1.15 + rnd() * 1.25)),
      immigrants_per_year: Math.round(rnd() * 40) / 10 });  // 0-4.0 /yr
  }
  return out;
}
function updateCityChrome() {
  const cats = colonies.reduce((t, c) => t + c.cats_total, 0);
  const intact = colonies.reduce((t, c) => t + c.intact_females, 0);
  const generated = citySeed !== null;
  $("mapCaption").innerHTML = `Abstract grid, <b>${generated ? "synthetic generated colonies" : "synthetic demo colonies"}</b> (${colonies.length} colonies, ${fmt(cats)} cats, ${fmt(intact)} intact females), letters A–R as in the allocation table below. Circle = colony size, green = funded by your budget, orange ring = abandonment hotspot (≥3 newcomers/yr in this ${generated ? "synthetic city" : "demo"}). Tap a colony to inspect — and edit it; the model re-solves live.`;
  $("cityStatus").textContent = generated
    ? `Synthetic generated city (seed ${citySeed}): 18 new colonies drawn from the same aggregate distributions as the demo — not real places or field data. Map, table, KPIs and allocation have all re-solved; generate again for another city, or reset to the demo.`
    : "Demo city (synthetic): the fixed 18-colony set behind the headline numbers. Generate a fresh synthetic city to check the allocator is not tuned to one map.";
  $("resetCity").disabled = !generated;
}
function setCity(next, seed) {
  colonies = next; citySeed = seed; selected = null;
  $("colony").textContent = "Select a colony…";
  $("receipt").innerHTML = "";  // vouchers from the previous city no longer apply
  solve();
}
const $ = id => document.getElementById(id);
const fmt = n => Math.round(n).toLocaleString("en-MY");
const one = n => (Math.round(10 * n) / 10).toLocaleString("en-MY", {minimumFractionDigits: 1, maximumFractionDigits: 1});
const pct = c => Math.round(100 * c) + "%";
const pl = (n, oneWord, manyWord) => n === 1 ? oneWord : (manyWord || oneWord + "s");
const curParams = () => M.params({cost_per_spay_rm: cost, maintain_coverage: $("maint").checked,
                                  hotspot_floor: $("floor").checked});
const line = s => `${one(s.surviving_kittens_averted)} surviving kittens · ${fmt(s.births_averted)} births · ${fmt(s.end_population_with)} cats in 3 years · RM${fmt(s.total_cost_rm)} all-in`;

function solve() {
  updateCityChrome();
  const budget = +$("budget").value, p = curParams();
  const pu = M.params(Object.assign({}, p, {hotspot_floor: false}));
  const alloc = M.greedy(colonies, budget, p);
  const opt = M.summarise(colonies, alloc, p, budget);
  const unc = M.summarise(colonies, M.greedy(colonies, budget, pu), pu, budget);
  const spr = M.summarise(colonies, M.spread(colonies, budget, p), p, budget);
  const lg = M.summarise(colonies, M.largestFirst(colonies, budget, p), p, budget);
  const spays = opt.spays_funded;
  const iv = spays ? M.fertilityInterval(colonies, budget, p) : null;
  current = {budget, alloc, opt, unc, spr, lg, p};
  $("budgetLabel").textContent = "RM" + fmt(budget);
  $("kSurv").textContent = one(opt.surviving_kittens_averted);
  $("kSpays").textContent = spays;
  $("kColonies").textContent = opt.colonies_funded + " / " + colonies.length;
  $("kPop").textContent = fmt(opt.end_population_with); $("kPop0").textContent = fmt(opt.end_population_without);
  const max = Math.max(opt.surviving_kittens_averted, spr.surviving_kittens_averted,
                       lg.surviving_kittens_averted, 1);
  $("optTxt").textContent = line(opt); $("sprTxt").textContent = line(spr); $("lgTxt").textContent = line(lg);
  $("optBar").style.width = (100*opt.surviving_kittens_averted/max) + "%";
  $("sprBar").style.width = (100*spr.surviving_kittens_averted/max) + "%";
  $("lgBar").style.width = (100*lg.surviving_kittens_averted/max) + "%";
  $("interval").textContent = spays
    ? `Uncertainty, not false precision: at low–high published fertility (1.0–2.0 litters/year, allocation re-solved) this budget averts roughly ${fmt(iv.surviving_kittens[0])}–${fmt(iv.surviving_kittens[1])} surviving kittens (${fmt(iv.births[0])}–${fmt(iv.births[1])} births). Every strategy is charged the same all-in costs (clinic + trapping curve, 90% coverage ceiling${p.maintain_coverage ? ", maintenance reserved" : ""}).`
    : "Move the budget slider to allocate vouchers.";
  const covs = colonies.map((c,i)=>alloc[i] ? M.coverage(c, alloc[i]) : null).filter(c=>c !== null);
  const covNote = covs.length
    ? ` Funded female coverage here is ${pct(Math.min(...covs))}–${pct(Math.max(...covs))}, against the 90% one-round ceiling: maximising surviving kittens concentrates far more than maximising births did, but expensive last cats still stop it "finishing" everything.`
    : "";
  const birthsNote = spays && spr.births_averted >= opt.births_averted
    ? ` Honest secondary metric: spreading evenly averts ${spr.births_averted > opt.births_averted ? "slightly more" : "as many"} <i>births</i> (${fmt(spr.births_averted)} vs ${fmt(opt.births_averted)}) — many of those kittens would not have survived in dense colonies, which is exactly why births is no longer the headline.`
    : "";
  $("insight").innerHTML = spays && spr.surviving_kittens_averted
    ? `Same money, <b>${Math.round(100*(opt.surviving_kittens_averted/spr.surviving_kittens_averted-1))}% more surviving kittens averted</b> than spreading evenly, by funding ${opt.colonies_funded} ${pl(opt.colonies_funded, "colony", "colonies")} instead of ${spr.colonies_funded}.${covNote}${birthsNote}`
    : "";
  // The hotspot floor, and what it costs at THIS budget, always on screen.
  const h = opt.hotspot, hu = unc.hotspot;
  const loss = unc.surviving_kittens_averted - opt.surviving_kittens_averted;
  const lossPct = unc.surviving_kittens_averted ? 100 * loss / unc.surviving_kittens_averted : 0;
  const costTxt = loss > 0.05
    ? `<b>Measured cost: ${one(loss)} surviving kittens (${one(lossPct)}%)</b> versus the unconstrained optimiser (${one(unc.surviving_kittens_averted)}).`
    : loss < -0.05
    ? `At this budget the floor version scores ${one(-loss)} <i>more</i> than unconstrained greedy — that is an artefact of a greedy heuristic, not free fairness, and we do not sell it as one.`
    : `No measured cost at this budget (hotspots already win their share openly, or whole cats land in the same place).`;
  $("floorNote").innerHTML = !spays ? "" : p.hotspot_floor && h.colonies === 0
    ? `<b>Hotspot floor on, but this synthetic city has no abandonment-hotspot colonies</b> (none at ≥${h.threshold_per_year} newcomers/yr), so there is nothing for the protected quarter to reserve and the optimiser runs openly.`
    : !p.hotspot_floor
    ? `<b>Hotspot floor OFF.</b> The unconstrained optimiser gives the ${h.colonies} abandonment-hotspot colonies (≥${h.threshold_per_year} newcomers/yr) <b>RM${fmt(h.spend_rm)} (${h.share_of_budget_pct}% of this pool, ${h.spays} ${pl(h.spays, "spay")} in ${h.colonies_funded}/${h.colonies} colonies)</b>. Efficiency alone can abandon exactly the places abandonment is worst — tick the floor to protect a quarter of the pool.`
    : !h.floor_active
    ? `<b>Hotspot floor inactive at this pool size:</b> the protected quarter (RM${fmt(p.hotspot_floor_share*budget)}) cannot buy even one whole hotspot spay all-in${p.maintain_coverage ? ", maintenance included" : ""}, so nothing is held back and no money is stranded. Small pools should accumulate into a funding round rather than have their only voucher dictated.`
    : `<b>Hotspot floor on:</b> hotspot colonies (≥${h.threshold_per_year} newcomers/yr, ${h.colonies} of ${colonies.length} here) hold <b>RM${fmt(h.spend_rm)} — ${h.share_of_budget_pct}% of this pool</b> (${h.spays} ${pl(h.spays, "spay")} in ${h.colonies_funded}/${h.colonies} hotspot colonies; pooled hotspot female coverage ${h.female_coverage_without_pct}% → ${h.female_coverage_pct}%), versus RM${fmt(hu.spend_rm)} (${hu.share_of_budget_pct}%) unconstrained. ${costTxt} Whole cats are discrete, so the realised share can land a little under or well over 25%. The floor protects hotspots as a group; inside the group the most effective colony goes first, so one round does not guarantee every hotspot a voucher — production needs rotation across rounds.`;
  // Maintenance need is shown whether or not it is reserved.
  const pM = M.params(Object.assign({}, p, {maintain_coverage: true}));
  const need = M.benefit(colonies, alloc, pM);
  $("costNote").innerHTML = !spays ? "" : p.maintain_coverage
    ? `Budget split: <b>RM${fmt(opt.initial_cost_rm)} initial round + RM${fmt(opt.maintenance_cost_rm)} maintenance reserve</b> (~${opt.maintenance_spays_expected} expected ${pl(opt.maintenance_spays_expected, "spay")} in years 2–3 to hold coverage against newcomers); RM${fmt(opt.unspent_rm)} cannot buy another spay and stays in the pool. Maintenance need continues after year 3 — a colony is a commitment, not a one-off.`
    : `All-in cost RM${fmt(opt.total_cost_rm)}; RM${fmt(opt.unspent_rm)} cannot buy another spay and stays in the pool. <b>Not included: maintenance.</b> New intact cats keep arriving — holding this allocation's coverage against immigration in years 2–3 would take ~${need.maintenance_spays_expected} more ${pl(need.maintenance_spays_expected, "spay")} (RM${fmt(need.maintenance_cost_rm)}) and avert ~${one(need.surviving_kittens_averted - opt.surviving_kittens_averted)} more surviving kittens (${fmt(need.births_averted - opt.births_averted)} births). Tick "Reserve immigration maintenance" to fit it inside the budget instead.`;
  const hot = M.hotspotIndices(colonies, p);
  const rows = colonies.map((c,i)=>[c,alloc[i],i]).filter(([,a])=>a>0)
    .map(([c,a,i])=>{ const m = M.maintenancePerYear(c, a, p);
      return `<tr><td>${c.name}${hot.includes(i) ? " <b>· hotspot</b>" : ""}</td><td>${a} ${pl(a, "spay")} · ${pct(M.coverage(c,a))} of females</td><td>RM${fmt(M.initialCost(c,a,p))}</td><td>${m.spays < 0.05 ? "negligible" : "~" + m.spays.toFixed(1) + " spays/yr · RM" + fmt(m.cost_rm) + "/yr"}</td></tr>`; }).join("");
  $("alloc").innerHTML = rows ? `<div class="table-wrap"><table class="alloc"><tr><th>Funded colony (synthetic)</th><th>Vouchers</th><th>All-in initial cost</th><th>Maintenance need</th></tr>${rows}</table></div>` : "";
  drawMap(alloc); if (selected !== null) showColony(selected, false);
}
function drawMap(alloc) {
  let s = "", labels = "";
  const hot = M.hotspotIndices(colonies, current.p);
  for (let g=0; g<=100; g+=20) s += `<line x1="${g}" y1="0" x2="${g}" y2="100" stroke="#d8e0d2"/><line x1="0" y1="${g}" x2="100" y2="${g}" stroke="#d8e0d2"/>`;
  colonies.forEach((c,i)=>{
    const r = 1.6 + Math.sqrt(c.cats_total)*0.55, cov = M.coverage(c, alloc[i]);
    const fill = alloc[i] ? (cov>=0.8 ? "#0b6b4f" : cov>=0.5 ? "#2e8a68" : "#58a87e") : "#c8bfa5";
    const stroke = selected===i ? "#123a30" : hot.includes(i) ? "#c2611a" : "#fff";
    s += `<circle data-i="${i}" cx="${c.x}" cy="${100-c.y}" r="${r}" fill="${fill}" fill-opacity=".85" stroke="${stroke}" stroke-width="${selected===i?1:hot.includes(i)?.7:.4}" style="cursor:pointer"><title>${c.name}${hot.includes(i)?" (abandonment hotspot)":""}: ${c.cats_total} cats, ~${c.immigrants_per_year} newcomers/yr, ${alloc[i]} ${pl(alloc[i], "voucher")}, ${pct(cov)} female coverage</title></circle>`;
    labels += `<text x="${c.x}" y="${100-c.y}" fill="${alloc[i] ? "#fff" : "#4a4230"}" stroke="${alloc[i] ? "#0b6b4f" : "#eef3ec"}">${c.name.split(" ").pop()}</text>`;
  });
  $("map").innerHTML = s + labels;
  $("map").querySelectorAll("circle").forEach(el => el.addEventListener("click", () => showColony(+el.dataset.i, true)));
}
function showColony(i, redraw) {
  selected = i; const c = colonies[i], p = current.p, a = current.alloc[i];
  const cap = M.maxSpays(c, p);
  const next = a < cap ? `next spay here costs ~RM${fmt(M.marginalCost(c, a, M.params({cost_per_spay_rm: cost})))} all-in`
                       : "at the 90% one-round ceiling";
  const m = M.maintenancePerYear(c, a, p);
  const hot = M.hotspotIndices(colonies, p).includes(i);
  $("colony").innerHTML = `<b>${c.name}</b> (synthetic)${hot ? " · <b>abandonment hotspot</b>" : ""} · ${c.cats_total} cats · ${c.sterilised_females} females already sterilised · ~${c.immigrants_per_year} newcomers/yr · funded now: <b>${a} ${pl(a, "voucher")}</b> (${pct(M.coverage(c,a))} of females; ceiling ${cap} ${pl(cap, "spay")}; ${next})${a ? ` · maintenance need ~${m.spays.toFixed(1)} spays/yr (RM${fmt(m.cost_rm)}/yr)` : ""}<br>
  <label>Intact females <input id="editIntact" type="number" min="0" max="60" value="${c.intact_females}" style="width:80px"></label>
  <span class="muted">edit it — the allocation re-solves instantly</span>`;
  $("editIntact").addEventListener("change", e => {
    const v = Math.max(0, Math.min(60, +e.target.value || 0));
    c.cats_total += v - c.intact_females; c.intact_females = v; solve();
  });
  if (redraw) drawMap(current.alloc);
}
$("budget").addEventListener("input", solve);
$("maint").addEventListener("change", solve);
$("floor").addEventListener("change", solve);
function setCost(v){ cost=v;
  $("cost200").setAttribute("aria-pressed", v===200); $("cost50").setAttribute("aria-pressed", v===50);
  $("cost200").className = v===200?"":"ghost"; $("cost50").className = v===50?"":"ghost"; solve(); }
$("cost200").addEventListener("click", ()=>setCost(200));
$("cost50").addEventListener("click", ()=>setCost(50));
$("genCity").addEventListener("click", () => {
  let seed = (Math.floor(Math.random() * 0xffffffff) ^ Date.now()) >>> 0;
  if (seed === citySeed) seed = (seed + 1) >>> 0;
  setCity(generateSyntheticCity(seed), seed);
});
$("resetCity").addEventListener("click", () =>
  setCity(JSON.parse(JSON.stringify(M.COLONIES)), null));
$("pay").addEventListener("click", () => {
  const amt = Math.max(0, +$("amt").value || 0), p = curParams();
  const alloc = M.greedy(colonies, amt, p), b = M.summarise(colonies, alloc, p, amt);
  if (!b.spays_funded) { $("receipt").innerHTML = `<p>RM${fmt(amt)} doesn't cover one all-in spay yet (RM${cost} clinic + trapping) — in production it would join the pool until it does.</p>`; return; }
  const iv = M.fertilityInterval(colonies, amt, p), h = b.hotspot;
  const floorTxt = !p.hotspot_floor ? " Hotspot floor off for this simulation."
    : !h.floor_active ? " The hotspot floor did not activate: this pool's protected quarter cannot buy one whole hotspot spay, so in production it would accumulate into a larger round."
    : ` Hotspot colonies hold RM${fmt(h.spend_rm)} (${h.share_of_budget_pct}% of the pool).`;
  const totalCap = colonies.reduce((t,c)=>t + M.maxSpays(c, p), 0);
  const capNote = b.spays_funded >= totalCap
    ? ` This pool is larger than one round can spend here: every colony is already at the 90% one-round ceiling (${totalCap} spays), so RM${fmt(b.unspent_rm)} stays in the pool for later rounds and maintenance — which is also why shares of the full pool look small. The hotspot floor has not failed; there is simply nothing left to buy this round.`
    : "";
  const vouchers = colonies.map((c,i)=>[c,alloc[i]]).filter(([,a])=>a>0)
    .map(([c,a],k)=>`<li><code>DEMO-VOUCHER-${String(k+1).padStart(3,"0")}</code> — ${a} ${pl(a, "spay")}, ${c.name} (${pct(M.coverage(c,a))} of females), escrow RM${fmt(M.initialCost(c,a,p))} all-in · status: <b class="vstatus">awaiting clinic proof</b></li>`).join("");
  $("receipt").innerHTML = `<p><b>Simulated receipt.</b> RM${fmt(amt)} → ${b.spays_funded} ${pl(b.spays_funded, "spay")} for RM${fmt(b.total_cost_rm)} all-in${p.maintain_coverage ? ` (including RM${fmt(b.maintenance_cost_rm)} maintenance reserve)` : ""}, RM${fmt(b.unspent_rm)} left in the pool, expected to avert roughly
  <b>${fmt(iv.surviving_kittens[0])}–${fmt(iv.surviving_kittens[1])} surviving kittens</b> over 3 years (central estimate ${one(b.surviving_kittens_averted)}; ${fmt(b.births_averted)} births).${capNote}${floorTxt} No real money moved.</p>
  <ul>${vouchers}</ul>
  <button id="verify" class="ghost">Simulate clinic verification</button> <span id="vstat" class="muted"></span>`;
  $("verify").addEventListener("click", () => {
    $("receipt").querySelectorAll(".vstatus").forEach(el => el.textContent = "verified — escrow released");
    $("verify").disabled = true;
    $("vstat").textContent =
    "Certificate + ear-tip photo + receipt checked → escrow released to clinic. (Simulated; production needs human or audited review of proof.)"; });
});
solve();
