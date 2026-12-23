# Nine Lives Fund — fund the colony, not just the cat

**Live demo: https://nine-lives-fund.pages.dev/**

Adoption saves one cat. Neutering saves a street. Nine Lives Fund, built for
the PetFinder.my "AI Fur Good" competition, pools donations for free-roaming
cat colonies and uses a population model to decide where each ringgit averts
the most kittens that would actually have survived — while protecting a
share of every pool for abandonment hotspots that pure efficiency would
skip. In the proposed product, money is held in escrow and released to
partner clinics only against veterinary proof of neutering.

> **Status, plainly:** this is a competition demo. All 18 colonies
> (520 cats, 228 intact females), locations and payments in the demo are
> **synthetic and simulated**, labelled as such on every page. No real
> payment is taken, no real colony is funded, and production would need a
> Malaysian payment rail, a regulated escrow/payment partner, clinic
> agreements and identity checks.

## What the model does

- **Primary metric: surviving kittens averted** over three years (kittens
  that would have lived to 6 months), not births. Births flatter the model:
  most kittens would not survive, and density dependence compensates some
  of the rest. Births and end population are reported alongside every
  allocation, and the objective is switchable in code.
- **Real all-in costs.** A greedy optimiser re-simulates each candidate spay
  and buys the best marginal benefit per ringgit, charging the clinic price
  plus a trapping extra that rises steeply with coverage (RM200 clinic price
  → about RM225 per spay at 50% female coverage, RM284 at 75%, RM346 at
  90%), never past a 90% one-round female-coverage ceiling. Money that
  cannot buy another whole spay is reported unspent. Baselines
  (spread-evenly, largest-colony-first) pay exactly the same costs. Greedy
  benefit/cost is an explainable heuristic, not a proof of optimality.
  The clinic price is never the all-in cost: in the default RM5,000
  allocation, 21 spays cost RM4,863 all-in (about RM232 each), so RM200
  alone does not yet cover one all-in spay and small donations pool.
  In production budgeting the trapping labour behind that extra should be
  itemised, not hidden: professional rescuers in Kuala Lumpur, Penang and
  Ipoh quote roughly **RM50 per cat** for trapping and transport to the
  clinic, plus about RM15 transport/consumables. The RM50 subsidised tier
  is therefore a **surgery-only** price — roughly RM115–185 all-in once
  labour and transport are counted — and the model's trapping curve is a
  stated assumption to be calibrated against those itemised costs and
  rescuer logs, not a measured tariff.
- **Abandonment-hotspot floor — policy, priced in public.** Measured on the
  synthetic demo, the unconstrained optimiser gives high-immigration
  colonies RM0 of a RM5,000 pool, because newcomers dilute coverage. So the
  product reserves 25% of each pool for hotspot colonies (≥3.0 expected
  newcomers/year in this demo; a demo calibration that must be re-set from
  measured inflow), releasing any reserve they do not need. Default on,
  switchable, and its measured cost is shown: at RM5,000/RM200, 54.9
  surviving kittens averted instead of 57.1 unconstrained (2.2 kittens,
  3.9%), versus 32.8 for spread-evenly and 45.6 for largest-first.
- **Intervals, not point claims.** At 1.0–2.0 litters/year the default pool
  averts 43.8–58.5 surviving kittens, and that fertility interval is not
  total uncertainty. Trapping, ceiling, maintenance and floor parameters
  are stated assumptions or policy choices awaiting rescuer logs, not
  measurements. Full parameters, sources, sensitivity and limitations are
  on the demo's [model & data page](https://nine-lives-fund.pages.dev/model.html)
  and in the notebook.
- **Monte Carlo, allocation re-solved every draw.** 500,000 paired draws
  (seed 20261223) sampled eight parameters from literature/market ranges —
  litters/year, litter size, kitten survival, adult mortality, clinic
  price, trapping-extra cap, coverage ceiling and an immigration
  multiplier — and re-solved the greedy allocation with the hotspot floor
  against spread-evenly on identical costs each time. Optimised-plus-floor
  averts a median **51.9 surviving kittens** (5–95% interval 29.0–87.4;
  mean 54.5) versus a median 34.1 spread-evenly, winning in 100.00% of
  paired draws and by more than 10% in 99.62%, while funding fewer spays
  on average (23.1 versus 24.8). The median ratio is 1.47×, more
  conservative than the 1.67× at centre parameters, and the centre value
  54.9 sits high in the distribution — quote it with its interval. This
  is parameter uncertainty on synthetic colonies, not a forecast of real
  Malaysian impact: both strategies share each draw's parameters, so the
  100% is a paired-comparison result, not a guarantee in the field, and
  the interval width follows the chosen distributions. Uncertainty is
  driven mainly by kitten survival and clinic price.

## Method validation on real data

The forecasting method was validated on real open data before any Malaysian
claim was made. On City of Austin public-domain intake data (69,324 cat
intakes, Oct 2013–May 2025; kittens under 6 months are 60.9% of cat
intake), a harmonic ridge regression was backtested over 78 rolling months
(Nov 2018–Apr 2025, pandemic years included, retrained at every step).
One month ahead: MAE 45.95, versus 81.93 for the historical same-month mean
and 110.74 for seasonal naive. Three months ahead it only ties the seasonal
mean (81.86 versus 81.93), so we do not claim precise long-horizon
forecasting. Temperate Austin's kitten intake peaks 9.09× above its February
trough; tropical Malaysia likely breeds year-round, so Austin's calendar is
**not** transplanted. Austin validates the method; Malaysian timing needs
local shelter/rescuer intake logs, which we do not yet have and will not
invent.

## Trust and provenance: how money is meant to move

The demo simulates this flow; production would need the partners named in
the status note above. The design keeps three money lines separate so no
one is paid for a claim only they can check:

- **Escrow first, proof before payment.** Donations are frozen in escrow
  against a voucher tied to one colony and one cat. The clinic is paid
  directly, and only against a neutering certificate, ear-tip photo and
  receipt uploaded for that voucher.
- **Labour is paid for delivery, not promises.** The rescuer never handles
  the surgery fee and the clinic never handles the labour fee. Trapping
  labour (about RM50/cat, above) is tied to successful delivery and
  release, with a final portion held for a 30-day colony recheck
  (ear-tip count against the baseline), so abandoning a colony after
  release has a cost.
- **A checkable record per cat.** Each funded cat carries a timeline —
  baseline colony photo and individual pattern record at registration,
  trapping, surgery proof, release, recheck — and every payment points
  at its proof. Colony locations are shown blurred to neighbourhood
  level, baseline counts cap what a colony can claim, and clinics are
  assigned in rotation rather than chosen by the rescuer, so collusion
  has to survive a public ledger.
- **Parameter provenance is tiered.** Literature values, market prices
  and planning assumptions are labelled as such wherever they appear
  (model page, notebook, this README); assumptions are sensitivity-tested
  and are to be replaced by rescuer and clinic logs in a pilot, not
  presented as measurements. Synthetic colonies and simulated payments
  are labelled on every page of the demo.

## Repository layout

| Path | What it is |
|---|---|
| `site/` | Static demo (pure HTML/CSS/JS, no build step): allocator, model & data page, JS port of the model, parity and UI tests, five labelled illustrative synthetic scenario cards and a donor-impact band, and a "Generate a fresh synthetic city" input that redraws 18 colonies under a shown seed and re-solves live (reset restores the fixed demo city) |
| `01_fetch_data.py` | Downloads the public-domain Austin cat intakes via the Socrata API (licence read from dataset metadata and asserted) |
| `02_forecast.py` | Monthly kitten-intake forecasting with rolling-origin backtest |
| `03_population_allocation.py` | Population dynamics + budget allocator (surviving kittens, trapping costs, hotspot floor, sensitivity, sweep) |
| `04_competition_data.py` | **Aggregate-only** analysis of the competition starter data; writes no individual record (see Data below) |
| `demo_colonies.py` | Fixed-seed **synthetic** demo colony generator |
| `nine-lives-fund.ipynb` | Self-contained notebook: validation, competition aggregates, model, sensitivity, regression checks |
| `data/` | Synthetic demo data, Austin monthly aggregates and backtest results, model outputs, and competition **aggregates only** |

## Reproduce

Tested with Python 3.12.3 (numpy 1.26.4, pandas 2.1.4, matplotlib 3.6.3)
and Node 24 for the site tests. All paths are relative to the repository.

```bash
pip install -r requirements.txt

# Model + synthetic demo (no network, no competition data needed).
# Regenerates data/demo_colonies_synthetic.csv, data/allocation_example.csv
# and data/allocation_results.json
python3 03_population_allocation.py

# Site tests: 93 Python/JavaScript parity checks, then headless UI flow
cd site && node parity_test.js && node ui_test.js && cd ..

# Run the demo locally (or just open site/index.html)
python3 -m http.server 8765 --directory site   # http://localhost:8765/

# Austin validation (01 needs network access to data.austintexas.gov;
# the raw 3.3 MB CSV is deliberately not committed)
python3 01_fetch_data.py    # writes data/austin_cat_intakes.csv + metadata
python3 02_forecast.py      # writes austin_monthly.csv, forecast_results.json, backtest_1m.csv
```

`04_competition_data.py` additionally requires your **own** copy of the
competition starter data, obtained by entering the competition, placed in
`data/competition/` (`train.csv`, `test.csv`, `StateLabels.csv`,
`BreedLabels.csv`). That folder is git-ignored and must never be committed.
The script reads those rows locally and writes only
`data/competition_aggregates.json` — counts, shares, quantiles and keyword
mention counts; no PetID/RescuerID value, name, description text or other
individual record reaches the output.

The notebook runs end to end on Kaggle with the competition data attached.
If the competition files are not found it enters an explicit degraded mode:
the competition recomputation is skipped (nothing is invented) and the
Austin, model and product sections still run. Its Austin section uses a
pinned monthly snapshot and, when the network allows, verifies it against
the live Socrata aggregate.

## Data sources and licences

- **City of Austin open data** — Austin Animal Center Intakes
  ([`wter-evkm`](https://data.austintexas.gov/d/wter-evkm)), **Public
  Domain**; the licence is read from the dataset metadata at run time and
  asserted in `01_fetch_data.py`, not assumed. Only the columns needed for
  the monthly time series are downloaded; no animal names or found
  locations are kept. This repository commits only the monthly aggregate
  (`data/austin_monthly.csv`), the metadata and the backtest results, plus
  the download script — not the raw CSV.
- **PetFinder.my competition starter data** — **not included, in any form
  that contains records.** No PetFinder.my site was scraped. The entrant has
  entered the competition and the starter dataset has been analysed **in
  aggregate only** (18,965 listings; aggregates only publicly, no raw
  records in this repository or on the site). `data/competition_aggregates.json`
  contains aggregate statistics only (the column *names* appear once in an
  encoding check; no values for any individual do). Those aggregates
  describe the rescue system's load, not a census of street cats.
  Publication is limited to these aggregates and the aggregate-only
  analysis script; raw competition records are never included here or on
  the site.
- **Literature parameters** — 1.4 litters/year, 3.0 kittens/litter and 25%
  kitten survival to 6 months: Nutter et al. 2004, JAVMA 225:1399–1402
  (free-roaming cats). 15%/year adult mortality: *Animals* 2025, 15, 3576
  (TNR simulation parameters). Clinic neutering price RM200 typical / RM50
  subsidised: Bernama, 15 Apr 2026 (SPCA Selangor). Everything else —
  density-dependent survival, trapping extra, 90% ceiling, immigration
  maintenance, hotspot cut and 25% floor — is a labelled assumption or
  policy choice, sensitivity-tested in the notebook.

## Synthetic data

Allocator colonies are a **synthetic demo**: fixed seed (`20261221`),
generic names (Demo colony A–R), an abstract x/y grid rather than real
coordinates, and invented colony sizes, carrying capacities and immigration
rates. `data/demo_colonies_synthetic.csv` carries a
`SYNTHETIC DEMO - not real field data` status on every row, and every page
of the site is labelled. The demo colonies remain synthetic because the
competition starter data has no colony locations or dates to calibrate them
with. Payments, vouchers and verification in the demo are simulated.

## Running cost

**US$10 infrastructure per 1,000 monthly active users per month, mostly
fixed** — the same basis as the writeup and the site, not a free-tier
headline. Assumptions: 1,000 monthly active users, five sessions each,
~50 KB of static files per session before caching (~250 MB/month), and 20
dynamic calls per user in production. Inference is browser-side (heaviest
demo solve ~8.6 ms in Node), with no server, GPU or paid API. Cloudflare's
free tier makes static requests free and unlimited, but caps builds at
500/month, files at 20,000/25 MiB, and dynamic Functions at 100,000
requests/day shared. Our 20,000 calls/month fit, yet production should
budget the US$5/month Workers Paid minimum rather than depend on free quota;
plus US$1 domain and US$4 storage/backups/monitoring allowances gives the
US$10 above. The static demo alone is near US$0 plus domain.

Separately, and not hidden in that figure: proof review is labour
(illustratively 50 vouchers/month × ten minutes = 8.3 hours, priced at
local fully loaded rates), and payment fees scale with donations (an
illustrative 1–3% on RM5,000 is RM50–150, to confirm and disclose).
Neutering itself — RM50–200/cat clinic price plus trapping effort and
maintenance, escrowed — is donor-funded programme cost, not overhead.

## AI assistance disclosure

This project was developed with Muse, an AI assistant, used extensively
for code, data analysis, modelling experiments, the website, and drafting
and editing text including the writeup. The entrant chose the direction and
the primary metric and is responsible for the submission and its claims.
Model numbers are outputs of the reproducible scripts in the notebook and
repository; synthetic data, assumptions and illustrative cost allowances are
labelled as such.

(This is the same disclosure as section 5 of the site's model & data page.)

## Licence

Code in this repository is released under the [MIT Licence](LICENSE).
The MIT Licence
covers this project's code and text only — not the City of Austin data
(Public Domain, as above) and not the competition starter data, which is
not included and remains subject to the competition's rules.
