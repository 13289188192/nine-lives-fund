// Headless UI flow test with a minimal DOM stub (no jsdom/browser in this
// environment): runs the real model.js + app.js, drives slider, cost
// toggle, maintenance + hotspot-floor checkboxes, colony edit and simulated
// donation. It verifies logic and rendered text, NOT layout/screenshots.
// Stub defaults mirror index.html (budget RM5,000, floor checked).
const fs = require("fs"), vm = require("vm"), path = require("path");
const els = {};
function el(id) {
  if (!els[id]) els[id] = { id, value: id === "budget" ? "5000" : id === "amt" ? "1000" : "",
    checked: id === "floor", textContent: "", innerHTML: "", style: {}, className: "", dataset: {},
    handlers: {}, addEventListener(t, f) { this.handlers[t] = f; },
    setAttribute() {}, querySelectorAll() { return []; } };
  return els[id];
}
const ctx = { console, document: { getElementById: el } };
ctx.window = ctx; ctx.globalThis = ctx; vm.createContext(ctx);
for (const f of ["model.js", "app.js"])
  vm.runInContext(fs.readFileSync(path.join(__dirname, f), "utf8"), ctx, { filename: f });

let fail = 0;
function ok(name, cond, extra) { console.log((cond ? "PASS" : "FAIL") + " " + name + (cond ? "" : "  " + extra)); if (!cond) fail++; }
ok("primary KPI surviving kittens 54.9", els.kSurv.textContent === "54.9", els.kSurv.textContent);
ok("initial RM5000 floor on: 21 spays, 4 colonies", els.kSpays.textContent === 21 && els.kColonies.textContent === "4 / 18",
   els.kSpays.textContent + " " + els.kColonies.textContent);
ok("optimised line: surviving first, births+end pop kept",
   /54\.9 surviving kittens · 358 births · 836 cats/.test(els.optTxt.textContent), els.optTxt.textContent);
ok("spread + largest baselines shown", els.sprTxt.textContent.includes("32.8 surviving") &&
   els.lgTxt.textContent.includes("45.6 surviving"), els.sprTxt.textContent + " | " + els.lgTxt.textContent);
ok("insight surviving headline", els.insight.innerHTML.includes("67% more surviving kittens"), els.insight.innerHTML);
ok("honest births secondary (spread ahead)", els.insight.innerHTML.includes("slightly more") &&
   els.insight.innerHTML.includes("361 vs 358"), els.insight.innerHTML);
ok("floor share + measured cost shown", els.floorNote.innerHTML.includes("25% of this pool") &&
   els.floorNote.innerHTML.includes("Measured cost: 2.2 surviving kittens (3.9%)"), els.floorNote.innerHTML);
ok("floor group limit stated", els.floorNote.innerHTML.includes("does not guarantee every hotspot"), els.floorNote.innerHTML);
ok("alloc table marks hotspot", els.alloc.innerHTML.includes("· hotspot") && els.alloc.innerHTML.includes("Maintenance need"),
   els.alloc.innerHTML.slice(0,300));
ok("interval surviving first", /44–59 surviving kittens \(230–580 births\)/.test(els.interval.textContent), els.interval.textContent);
ok("maintenance need shown unreserved", els.costNote.innerHTML.includes("Not included: maintenance"), els.costNote.innerHTML);

els.floor.checked = false; els.floor.handlers.change();
ok("floor off: 57.1, 3 colonies, hotspots RM0 called out", els.kSurv.textContent === "57.1" &&
   els.kColonies.textContent === "3 / 18" && els.floorNote.innerHTML.includes("RM0 (0%"),
   els.kSurv.textContent + " " + els.floorNote.innerHTML);
els.floor.checked = true; els.floor.handlers.change();

els.maint.checked = true; els.maint.handlers.change();
ok("maintenance reserved: 54.5, budget split, floor share 21%", els.kSurv.textContent === "54.5" &&
   els.costNote.innerHTML.includes("maintenance reserve") && els.floorNote.innerHTML.includes("21% of this pool"),
   els.kSurv.textContent + " " + els.floorNote.innerHTML);
els.maint.checked = false; els.maint.handlers.change();

els.cost50.handlers.click();
ok("subsidised RM5000: 65 spays, greedy artefact not sold as free fairness",
   els.kSpays.textContent === 65 && els.floorNote.innerHTML.includes("not free fairness"),
   els.kSpays.textContent + " " + els.floorNote.innerHTML);
els.cost200.handlers.click();
els.budget.value = "1000"; els.budget.handlers.input();
ok("RM1000: 4 spays, floor active, cost 13.9%", els.kSpays.textContent === 4 &&
   els.floorNote.innerHTML.includes("13.9%"), els.kSpays.textContent + " " + els.floorNote.innerHTML);
els.budget.value = "500"; els.budget.handlers.input();
ok("RM500: floor inactive, nothing stranded", els.floorNote.innerHTML.includes("floor inactive") &&
   els.kSpays.textContent === 2, els.floorNote.innerHTML);
els.budget.value = "0"; els.budget.handlers.input();
ok("RM0: no crash, 0 spays", els.kSpays.textContent === 0, els.kSpays.textContent);
els.budget.value = "20000"; els.budget.handlers.input();
ok("RM20000 solves, floor costs nothing here", els.kSpays.textContent > 50 &&
   els.floorNote.innerHTML.includes("No measured cost"), els.kSpays.textContent + " " + els.floorNote.innerHTML);
els.budget.value = "5000"; els.budget.handlers.input();

ctx.showColony(1, false);  // demo colony B, hotspot, unfunded at default
ok("colony detail hotspot + ceiling", els.colony.innerHTML.includes("abandonment hotspot") &&
   /ceiling 15 spays/.test(els.colony.innerHTML), els.colony.innerHTML);
els.editIntact.handlers.change({ target: { value: "30" } });
ok("judge edit re-solves", typeof els.kSpays.textContent === "number" && els.kSpays.textContent > 0, els.kSpays.textContent);

el("amt").value = "1000"; els.pay.handlers.click();
ok("donation receipt surviving interval + hotspot share", els.receipt.innerHTML.includes("surviving kittens</b>") &&
   els.receipt.innerHTML.includes("Hotspot colonies hold"), els.receipt.innerHTML.slice(0,400));
ok("verify button wired", typeof els.verify.handlers.click === "function");
els.verify.handlers.click();
ok("verification text", els.vstat.textContent.includes("escrow released"), els.vstat.textContent);
el("amt").value = "500"; els.pay.handlers.click();
ok("small donation: floor inactive explained", els.receipt.innerHTML.includes("did not activate"), els.receipt.innerHTML);
el("amt").value = "50"; els.pay.handlers.click();
ok("too-small donation pools", els.receipt.innerHTML.includes("join the pool"), els.receipt.innerHTML);
// Story cards: labelled illustrative/synthetic, no real people, no
// adoption-speed claim (red line).
const html = fs.readFileSync(path.join(__dirname, "index.html"), "utf8");
ok("5 story cards labelled illustrative synthetic scenario",
   (html.match(/Illustrative synthetic scenario/g) || []).length === 5 &&
   html.includes("not real people, places, case studies or quotes") &&
   html.includes("Left at the pasar") && html.includes("Kittens in the rain") &&
   html.includes("The feeder's round"), "");
ok("donor impact band: modelled, numbers match default allocation",
   html.includes("What your money actually does") && html.includes("modelled, on this synthetic demo") &&
   html.includes("roughly RM232 each") && html.includes("54.9 across 21") &&
   html.includes("54.9 vs 32.8") && html.includes("estimates, not promises"), "");
ok("no RM200-equals-one-spay overclaim (all-in cost stated)",
   html.includes("RM200 alone does not yet cover one all-in spay") &&
   !/RM200 (is|=) one (spay|cat)/.test(html), "");
ok("no adoption-speed claim anywhere on page",
   !/faster adoption|speeds? up adoption|adopt(ed)? (faster|sooner)/i.test(html), "");

// Fresh synthetic city generator: seeded, same aggregate distributions as
// demo_colonies.py, whole UI re-solves, reset restores the demo numbers.
ok("generator deterministic per seed, differs across seeds",
   JSON.stringify(ctx.generateSyntheticCity(12345)) === JSON.stringify(ctx.generateSyntheticCity(12345)) &&
   JSON.stringify(ctx.generateSyntheticCity(12345)) !== JSON.stringify(ctx.generateSyntheticCity(12346)), "");
const gen = ctx.generateSyntheticCity(999);
ok("generated city within demo distributions (18 colonies)",
   gen.length === 18 && gen.every(c => c.cats_total >= 8 && c.cats_total <= 45 &&
     c.immigrants_per_year >= 0 && c.immigrants_per_year <= 4 && c.intact_females > 0 &&
     c.intact_females + c.sterilised_females <= c.cats_total &&
     c.carrying_capacity >= c.cats_total && c.x >= 0 && c.x <= 100 && c.y >= 0 && c.y <= 100 &&
     c.name.startsWith("Synthetic colony")), JSON.stringify(gen[0]));
const mapBefore = els.map.innerHTML;
els.genCity.handlers.click();
ok("generate: synthetic generated city labelled with seed, map+caption rebuilt",
   /Synthetic generated city \(seed \d+\)/.test(els.cityStatus.textContent) &&
   els.mapCaption.innerHTML.includes("synthetic generated colonies") &&
   els.mapCaption.innerHTML.includes("18 colonies") && els.map.innerHTML !== mapBefore,
   els.cityStatus.textContent + " | " + els.mapCaption.innerHTML);
ok("generate: KPIs re-solved and self-consistent with optimised line",
   els.kColonies.textContent.endsWith(" / 18") && +els.kSurv.textContent > 0 &&
   els.optTxt.textContent.startsWith(els.kSurv.textContent + " surviving kittens") &&
   els.alloc.innerHTML.includes("Funded colony (synthetic)"),
   els.kSurv.textContent + " | " + els.optTxt.textContent);
const seedStatus1 = els.cityStatus.textContent;
els.genCity.handlers.click();
ok("generate again: new seed, new city",
   els.cityStatus.textContent !== seedStatus1 &&
   /Synthetic generated city \(seed \d+\)/.test(els.cityStatus.textContent), els.cityStatus.textContent);
els.resetCity.handlers.click();
ok("reset restores demo city numbers 54.9 / 32.8 / 45.6, 520 cats, 228 intact",
   els.kSurv.textContent === "54.9" && els.sprTxt.textContent.includes("32.8 surviving") &&
   els.lgTxt.textContent.includes("45.6 surviving") &&
   els.mapCaption.innerHTML.includes("synthetic demo colonies") &&
   els.mapCaption.innerHTML.includes("520 cats") && els.mapCaption.innerHTML.includes("228 intact females") &&
   els.cityStatus.textContent.startsWith("Demo city (synthetic)"),
   els.kSurv.textContent + " | " + els.mapCaption.innerHTML);

console.log(fail ? fail + " FAILURES" : "ALL UI FLOW CHECKS PASS"); process.exit(fail ? 1 : 0);
