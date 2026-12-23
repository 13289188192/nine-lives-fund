# Nine Lives Fund — static demo (v3 model)
Live: https://nine-lives-fund.pages.dev/
Pure HTML/CSS/JS, no build step. Open locally:
    cd site && python3 -m http.server 8765   # http://localhost:8765/
(or just open index.html). To deploy, upload this folder to Cloudflare Pages
or any static host.
model.js = JS port of ../03_population_allocation.py v3 (surviving kittens
averted as primary metric, births/end population secondary; abandonment-
hotspot floor — 25% of each pool protected for colonies with >=3 newcomers/yr,
default on, switchable; v2 trapping cost curve, 90% coverage ceiling,
optional immigration maintenance); `node parity_test.js` checks 93
full-summary parities against ../data/allocation_results.json and
`node ui_test.js` drives the UI flow headlessly (35 checks, see
parity_test.txt). The page also carries five labelled illustrative
synthetic scenario cards (not real people/places) plus a modelled
"what your money actually does" donor band tied to the default numbers and a "Generate a fresh
synthetic city" button that redraws 18 colonies from the same aggregate
distributions as demo_colonies.py under a shown random seed, re-solving
map/table/KPIs/allocation, with "Reset to demo city" restoring the fixed
demo numbers. All colonies/payments are synthetic demo data.
