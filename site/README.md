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
`node ui_test.js` drives the UI flow headlessly (see parity_test.txt).
All colonies/payments are synthetic demo data.
