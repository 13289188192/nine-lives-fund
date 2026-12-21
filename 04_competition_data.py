#!/usr/bin/env python3
"""
Nine Lives Fund — aggregate analysis of the PetFinder competition starter data.

Rules honoured here:
  * Raw competition rows are read locally only. Nothing individual is written:
    no PetID / RescuerID / Name / Description text ever reaches the output.
  * Output is aggregate statistics only (counts, shares, quantiles), plus
    keyword *mention counts* over descriptions — never quoted text.
  * The raw data must not be redistributed or put in a public repo/site.
    Only data/competition_aggregates.json is meant to travel.

Scope: train + test combined unless a section says otherwise
(AdoptionSpeed exists in train only). The two splits share no PetID and no
RescuerID, i.e. the split appears to be by rescuer, so combining does not
double-count listings. Rates are listing-based unless labelled
"animals"/"quantity-weighted" (Quantity = animals in that listing).

Encoding (2019 PetFinder.my competition, checked against the data below):
  Type 1=Dog 2=Cat | Gender 1=Male 2=Female 3=Mixed
  Sterilized/Vaccinated/Dewormed 1=Yes 2=No 3=Not Sure
  Age in months | Fee in RM | Health 1=Healthy 2=Minor 3=Serious 0=NA
  AdoptionSpeed 0..4, lower = faster, 4 = slowest / not adopted in window
  (exact day brackets are not in the local files, so they are not used).

Usage:  python3 04_competition_data.py
"""
import json
import os
import re

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "data", "competition")
OUT = os.path.join(HERE, "data", "competition_aggregates.json")

# Stage-1 population parameters (Nutter et al. 2004, JAVMA 225:1399-1402):
LITTERS_PER_YEAR = 1.4
KITTENS_PER_LITTER = 3.0
KITTEN_SURVIVAL_TO_6M = 0.25
ADULT_MONTHS = 6  # >=6 months counts as adult / sterilisable here


def r(x, n=4):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) else round(float(x), n)


def care(df, col):
    """Yes/No/Not-sure shares, listing-based, plus Yes among known (1|2)."""
    n = len(df)
    yes = int((df[col] == 1).sum()); no = int((df[col] == 2).sum()); ns = int((df[col] == 3).sum())
    return {
        "n_listings": n, "yes": yes, "no": no, "not_sure": ns,
        "yes_share_all": r(yes / n) if n else None,
        "no_share_all": r(no / n) if n else None,
        "not_sure_share": r(ns / n) if n else None,
        "yes_share_known": r(yes / (yes + no)) if (yes + no) else None,
    }


def speed(df):
    if not len(df):
        return {"n": 0}
    s = df["AdoptionSpeed"]
    return {"n": int(len(df)), "mean": r(s.mean(), 3),
            "share_fastest_two_0_1": r((s <= 1).mean()),
            "share_slowest_4": r((s == 4).mean()),
            "distribution": {str(k): int(v) for k, v in s.value_counts().sort_index().items()}}


def main():
    tr = pd.read_csv(os.path.join(SRC, "train.csv")); tr["split"] = "train"
    te = pd.read_csv(os.path.join(SRC, "test.csv")); te["split"] = "test"
    states = pd.read_csv(os.path.join(SRC, "StateLabels.csv"))
    breeds = pd.read_csv(os.path.join(SRC, "BreedLabels.csv"))
    d = pd.concat([tr, te], ignore_index=True)
    c = d[d.Type == 2].copy()          # cats
    kit, ad = c[c.Age < ADULT_MONTHS], c[c.Age >= ADULT_MONTHS]
    af = ad[ad.Gender == 2]            # adult female, Gender=2 only

    # ---------- encoding / sanity checks (aggregates only) ----------
    breed_type = dict(zip(breeds.BreedID, breeds.Type))
    known_breed = d[d.Breed1 != 0]
    date_like = [x for x in d.columns if re.search(r"date|time|month|year|day", x, re.I)]
    checks = {
        "breed1_type_matches_type_share": r((known_breed.Breed1.map(breed_type) == known_breed.Type).mean()),
        "breed1_zero_listings": int((d.Breed1 == 0).sum()),
        "gender3_mixed_always_quantity_gt1": bool((d[d.Gender == 3].Quantity > 1).all()),
        "health_values_present": sorted(int(x) for x in d.Health.unique()),
        "health_0_na_present": bool((d.Health == 0).any()),
        "age_months_max": int(d.Age.max()), "age_zero_listings": int((d.Age == 0).sum()),
        "age_over_240m_listings": int((d.Age > 240).sum()),
        "date_like_columns": date_like,
        "columns": [x for x in d.columns if x != "split"],
        "train_test_petid_overlap": int(len(set(tr.PetID) & set(te.PetID))),
        "train_test_rescuer_overlap": int(len(set(tr.RescuerID) & set(te.RescuerID))),
        "note": "Type coding corroborated by BreedLabels; Gender=3 only occurs on "
                "multi-animal listings, consistent with 'Mixed'. No date/listing-time "
                "field exists, so seasonality and listing flow cannot be measured. "
                "A few implausible ages exist; they do not move any share reported here.",
    }

    # ---------- composition ----------
    def comp(df):
        out = {}
        for t, name in [(1, "dogs"), (2, "cats")]:
            x = df[df.Type == t]
            out[name] = {"listings": int(len(x)), "listing_share": r(len(x) / len(df)),
                         "animals_quantity": int(x.Quantity.sum()),
                         "animal_share": r(x.Quantity.sum() / df.Quantity.sum())}
        out["listings_total"] = int(len(df)); out["animals_total"] = int(df.Quantity.sum())
        return out
    composition = {"combined": comp(d), "train": comp(tr), "test": comp(te)}

    # ---------- cat age structure ----------
    bins = [(-1, 1, "0-1m"), (1, 3, "2-3m"), (3, 5, "4-5m"),
            (5, 11, "6-11m"), (11, 35, "12-35m"), (35, 10**6, "36m+")]
    age_bins = []
    for lo, hi, lab in bins:
        x = c[(c.Age > lo) & (c.Age <= hi)]
        age_bins.append({"bin": lab, "listings": int(len(x)),
                         "listing_share": r(len(x) / len(c)),
                         "animals": int(x.Quantity.sum()),
                         "animal_share": r(x.Quantity.sum() / c.Quantity.sum())})
    cat_age = {
        "bins": age_bins,
        "median_age_months_listings": r(c.Age.median(), 1),
        "kitten_lt6m": {"listings": int(len(kit)), "listing_share": r(len(kit) / len(c)),
                        "animals": int(kit.Quantity.sum()),
                        "animal_share": r(kit.Quantity.sum() / c.Quantity.sum())},
        "adult_ge6m": {"listings": int(len(ad)), "listing_share": r(len(ad) / len(c)),
                       "animals": int(ad.Quantity.sum())},
        "adult_by_gender": {
            name: {"listings": int(len(ad[ad.Gender == g])),
                   "animals": int(ad[ad.Gender == g].Quantity.sum()),
                   "median_age_months": r(ad[ad.Gender == g].Age.median(), 1)}
            for g, name in [(1, "male"), (2, "female"), (3, "mixed_multi_animal")]},
        "domestic_hair_breed1_share": r(c.Breed1.map(dict(zip(breeds.BreedID, breeds.BreedName)))
                                        .fillna("").str.startswith("Domestic").mean()),
        "health": {str(k): r(v) for k, v in c.Health.value_counts(normalize=True).sort_index().items()},
        "note": "Mixed-gender adult listings are multi-animal bulk listings; the sex "
                "split inside them is unknown, so adult-female counts below are a floor.",
    }

    # ---------- care rates ----------
    groups = {"all_cats": c, "kittens_lt6m": kit, "adult_cats": ad,
              "adult_female": af, "adult_male": ad[ad.Gender == 1],
              "adult_mixed": ad[ad.Gender == 3], "dogs_all": d[d.Type == 1],
              "dogs_adult": d[(d.Type == 1) & (d.Age >= ADULT_MONTHS)]}
    care_rates = {g: {col.lower(): care(df, col)
                      for col in ["Sterilized", "Vaccinated", "Dewormed"]}
                  for g, df in groups.items()}
    care_rates["note"] = ("Listing-based, self-reported by rescuers at listing time. "
                          "'Not Sure' is kept visible; yes_share_known drops it. "
                          "Kitten sterilisation is low partly because many are below "
                          "typical sterilisation age — do not read it as neglect.")

    # ---------- sterilisation gap -> counterfactual litter potential ----------
    def potential(n_females):
        litters = n_females * LITTERS_PER_YEAR
        born = litters * KITTENS_PER_LITTER
        return {"females": int(n_females), "litters_per_year": r(litters, 1),
                "kittens_born_per_year": r(born, 1),
                "kittens_surviving_to_6m_per_year": r(born * KITTEN_SURVIVAL_TO_6M, 1)}
    unster = af[af.Sterilized == 2]; unsure = af[af.Sterilized == 3]
    gap = {
        "parameters": {"litters_per_year": LITTERS_PER_YEAR,
                       "kittens_per_litter": KITTENS_PER_LITTER,
                       "kitten_survival_to_6m": KITTEN_SURVIVAL_TO_6M,
                       "source": "Nutter et al. 2004, free-roaming cats (stage-1 model)"},
        "adult_female_confirmed_unsterilized": {
            "listings": int(len(unster)), "animals": int(unster.Quantity.sum()),
            "share_of_adult_female_listings": r(len(unster) / len(af))},
        "adult_female_not_sure": {"listings": int(len(unsure)),
                                  "animals": int(unsure.Quantity.sum())},
        "counterfactual_one_year_confirmed_only": potential(int(unster.Quantity.sum())),
        "counterfactual_one_year_incl_not_sure": potential(int(unster.Quantity.sum() + unsure.Quantity.sum())),
        "excluded_unknowns": {
            "adult_mixed_animals_sex_unknown": int(ad[ad.Gender == 3].Quantity.sum()),
            "adult_mixed_unsterilized_animals": int(ad[(ad.Gender == 3) & (ad.Sterilized == 2)].Quantity.sum()),
            "unsterilized_female_kittens_animals": int(c[(c.Age < 6) & (c.Gender == 2) & (c.Sterilized == 2)].Quantity.sum()),
            "unsterilized_mixed_kitten_animals": int(c[(c.Age < 6) & (c.Gender == 3) & (c.Sterilized == 2)].Quantity.sum())},
        "per_100_unsterilized_adult_females": potential(100),
        "warning": ("COUNTERFACTUAL, NOT A FORECAST. These are adoption-platform listings "
                    "accumulated over an unknown period (no date field), not a standing "
                    "free-roaming population and not an annual flow. Listed cats are already "
                    "rescued, often indoors, and many are sterilised by adopters later; "
                    "Nutter's rates are for free-roaming cats. Use the per-100-females "
                    "figure for narrative scale; do not claim the platform 'produces' "
                    "this many kittens, and do not size the Malaysian stray population from it."),
    }

    # ---------- states ----------
    state_name = dict(zip(states.StateID, states.StateName))
    state_rows = []
    for sid, x in d.groupby("State"):
        xc, xaf = x[x.Type == 2], af[af.State == sid]
        state_rows.append({
            "state": state_name.get(sid, str(sid)),
            "listings_all": int(len(x)), "share_all": r(len(x) / len(d)),
            "cat_listings": int(len(xc)), "share_of_cats": r(len(xc) / len(c)),
            "cat_animals": int(xc.Quantity.sum()),
            "adult_female_listings": int(len(xaf)),
            "adult_female_unsterilized": int((xaf.Sterilized == 2).sum()),
            "adult_female_sterilized_share": r((xaf.Sterilized == 1).mean()) if len(xaf) else None,
            "small_sample": bool(len(xaf) < 30)})
    state_rows.sort(key=lambda z: -z["listings_all"])
    klang = d[d.State.isin([41326, 41401])]  # Selangor + Kuala Lumpur
    states_out = {"rows": state_rows,
                  "selangor_plus_kuala_lumpur": {
                      "share_all_listings": r(len(klang) / len(d)),
                      "share_cat_listings": r(len(klang[klang.Type == 2]) / len(c))},
                  "note": "Platform-user geography, not stray-cat geography: it shows where "
                          "rescuers who list online are, which is exactly the reachable "
                          "pilot market, but not where need is greatest."}

    # ---------- rescuers ----------
    sz = d.groupby("RescuerID").size()
    c = c.copy(); c["rescuer_listings"] = c.RescuerID.map(sz)
    def bucket(n):
        return "1" if n == 1 else "2-3" if n <= 3 else "4-9" if n <= 9 else "10-49" if n <= 49 else "50+"
    order = ["1", "2-3", "4-9", "10-49", "50+"]
    c["rb"] = c.rescuer_listings.map(bucket)
    buckets = []
    for b in order:
        ids = sz[sz.map(bucket) == b]
        xa = c[(c.rb == b) & (c.Age >= ADULT_MONTHS)]
        buckets.append({
            "listings_per_rescuer_in_dataset": b,
            "rescuers": int(len(ids)), "share_of_rescuers": r(len(ids) / len(sz)),
            "listings": int(ids.sum()), "share_of_listings": r(ids.sum() / len(d)),
            "adult_cat_listings": int(len(xa)),
            "adult_cat_sterilized": care(xa, "Sterilized") if len(xa) else None,
            "adult_cat_vaccinated_yes_share": r((xa.Vaccinated == 1).mean()) if len(xa) else None,
            "adult_cat_fee_zero_share": r((xa.Fee == 0).mean()) if len(xa) else None})
    rescuers = {
        "rescuers_total": int(len(sz)), "rescuers_with_cats": int(c.RescuerID.nunique()),
        "listings_per_rescuer": {"median": r(sz.median(), 1), "mean": r(sz.mean(), 2),
                                 "p90": r(sz.quantile(.9), 1), "p99": r(sz.quantile(.99), 1),
                                 "max": int(sz.max())},
        "share_rescuers_1_listing": r((sz == 1).mean()),
        "share_rescuers_le3": r((sz <= 3).mean()), "share_rescuers_le9": r((sz <= 9).mean()),
        "share_listings_from_le3_rescuers": r(sz[sz <= 3].sum() / len(d)),
        "share_listings_from_le9_rescuers": r(sz[sz <= 9].sum() / len(d)),
        "rescuers_50plus": int((sz >= 50).sum()),
        "share_listings_top10_rescuers": r(sz.sort_values(ascending=False).head(10).sum() / len(d)),
        "buckets": buckets,
        "note": ("Counts are within this dataset only — an unknown time window and a sample "
                 "of the platform — so '1 listing' does not mean a one-time rescuer for life, "
                 "and RescuerID does not say individual vs shelter. The long tail is still "
                 "real evidence of a fragmented, mostly small-scale rescuer base, and the "
                 "sterilisation gap is concentrated in the small buckets."),
    }

    # ---------- fee & quantity ----------
    paid = c[c.Fee > 0]
    fee_qty = {
        "cat_fee_rm": {
            "free_share": r((c.Fee == 0).mean()), "median_all": r(c.Fee.median(), 1),
            "paid_listings": int(len(paid)), "paid_median": r(paid.Fee.median(), 1),
            "paid_p25": r(paid.Fee.quantile(.25), 1), "paid_p75": r(paid.Fee.quantile(.75), 1),
            "paid_p90": r(paid.Fee.quantile(.9), 1), "max": int(c.Fee.max()),
            "share_fee_ge_rm200": r((c.Fee >= 200).mean()),
            "share_fee_ge_rm50": r((c.Fee >= 50).mean()),
            "by_group_free_share": {"kittens": r((kit.Fee == 0).mean()),
                                    "adults": r((ad.Fee == 0).mean()),
                                    "adult_sterilized": r((ad[ad.Sterilized == 1].Fee == 0).mean()),
                                    "adult_unsterilized": r((ad[ad.Sterilized == 2].Fee == 0).mean())},
            "note": "Adoption fee asked by the rescuer, NOT veterinary cost. Compare with "
                    "stage-1 sterilisation price (about RM200 typical / RM50 subsidised): "
                    "the fee rarely covers one sterilisation."},
        "quantity_cats": {
            "multi_animal_listing_share": r((c.Quantity > 1).mean()),
            "multi_animal_listings": int((c.Quantity > 1).sum()),
            "animals_in_multi_listings_share": r(c[c.Quantity > 1].Quantity.sum() / c.Quantity.sum()),
            "median_quantity_multi": r(c[c.Quantity > 1].Quantity.median(), 1),
            "kitten_multi_share": r((kit.Quantity > 1).mean()),
            "kitten_multi_listings": int((kit.Quantity > 1).sum()),
            "kitten_animals_in_multi_share": r(kit[kit.Quantity > 1].Quantity.sum() / kit.Quantity.sum()),
            "adult_multi_share": r((ad.Quantity > 1).mean()),
            "dogs_multi_share": r((d[d.Type == 1].Quantity > 1).mean()),
            "note": "Quantity>1 with Age<6m is a proxy for whole-litter listings, not proof "
                    "of one litter, and never a colony size."},
    }

    # ---------- AdoptionSpeed (train cats only) ----------
    tc = tr[tr.Type == 2]
    adoption = {
        "scope": "train cats only; 0 = fastest, 4 = slowest / not adopted in window",
        "all_cats": speed(tc),
        "by_age": {lab: speed(tc[(tc.Age > lo) & (tc.Age <= hi)]) for lo, hi, lab in
                   [(-1, 5, "lt6m"), (5, 11, "6-11m"), (11, 35, "12-35m"), (35, 10**6, "36m+")]},
        "by_sterilized_all": {str(s): speed(tc[tc.Sterilized == s]) for s in (1, 2, 3)},
        "by_sterilized_adult": {str(s): speed(tc[(tc.Age >= 6) & (tc.Sterilized == s)]) for s in (1, 2, 3)},
        "by_sterilized_kitten": {str(s): speed(tc[(tc.Age < 6) & (tc.Sterilized == s)]) for s in (1, 2, 3)},
        "adult_confounders_by_sterilized": {
            str(s): {"median_age_months": r(x.Age.median(), 1), "mean_age_months": r(x.Age.mean(), 1),
                     "share_from_rescuers_10plus_listings": r((x.RescuerID.map(sz) >= 10).mean()),
                     "fee_zero_share": r((x.Fee == 0).mean())}
            for s in (1, 2, 3) for x in [tc[(tc.Age >= 6) & (tc.Sterilized == s)]]},
        "multi_animal": speed(tc[tc.Quantity > 1]), "single": speed(tc[tc.Quantity == 1]),
        "fee_free": speed(tc[tc.Fee == 0]), "fee_paid": speed(tc[tc.Fee > 0]),
        "dogs_all_train": speed(tr[tr.Type == 1]),
        "warning": ("Observational and confounded. Sterilised cats are NOT adopted faster "
                    "here, even within adults: they are much older on average and more often "
                    "come from larger rescuers, who may screen more strictly. Do not claim "
                    "sterilisation speeds adoption. The robust pattern is age: kittens move, "
                    "adults wait — which is an argument for preventing litters, not for "
                    "promising faster adoptions."),
    }

    # ---------- description keyword mentions (cats; counts only) ----------
    desc = c.Description.fillna("")
    have = desc.str.len() > 0
    patterns = {
        "stray": r"\bstray", "rescue_or_rescued": r"\brescu", "abandoned": r"\babandon",
        "dumped": r"\bdump", "street_or_roadside": r"\b(?:street|roadside|road side)\b",
        "feral": r"\bferal", "tnr": r"\btnr\b", "kitten": r"\bkitten",
        "mother_mama_mom": r"\b(?:mother|mama|mom)\b", "pregnant": r"\bpregnan",
        "neuter": r"\bneuter", "spay": r"\bspay", "sterilis_or_steriliz": r"\bsterili[sz]",
        "castrat_or_desex": r"\b(?:castrat|desex)", "vaccin": r"\bvaccin",
        "deworm": r"\bdeworm", "vet": r"\bvet", "urgent": r"\burgent",
        "malay_kucing_cat": r"\bkucing\b", "malay_terbiar_abandoned": r"\bterbiar",
        "malay_mandul_sterilised": r"mandul",
    }
    kw = {}
    masks = {}
    for k, p in patterns.items():
        m = desc.str.contains(p, case=False, regex=True) & have
        masks[k] = m
        kw[k] = {"listings": int(m.sum()), "share_of_cat_listings_with_text": r(m.sum() / have.sum())}
    unions = {
        "any_origin_stray_rescue_abandoned_dumped_street":
            masks["stray"] | masks["rescue_or_rescued"] | masks["abandoned"] | masks["dumped"] | masks["street_or_roadside"],
        "any_sterilisation_word":
            masks["neuter"] | masks["spay"] | masks["sterilis_or_steriliz"] | masks["castrat_or_desex"] | masks["malay_mandul_sterilised"],
        "mother_or_pregnant": masks["mother_mama_mom"] | masks["pregnant"],
    }
    for k, m in unions.items():
        kw[k] = {"listings": int(m.sum()), "share_of_cat_listings_with_text": r(m.sum() / have.sum())}
    # does a sterilisation word mean sterilised? (negation / future plans exist)
    sw = unions["any_sterilisation_word"]
    keywords = {
        "denominator_cat_listings_with_text": int(have.sum()),
        "cat_listings_total": int(len(c)),
        "mentions": kw,
        "sterilisation_word_by_sterilized_field": {
            str(s): {"n": int((c.Sterilized == s).sum()),
                     "mention_share": r(sw[c.Sterilized == s].mean())} for s in (1, 2, 3)},
        "note": ("Mention counts only; no text is reproduced. A mention is not a fact — "
                 "'not neutered yet' and 'will be spayed' both match, and rescuers who "
                 "write longer English descriptions are not a random subset. Use as "
                 "language/awareness evidence, never as prevalence of stray origin."),
    }

    out = {
        "meta": {
            "dataset": "PetFinder.my competition starter data (train+test), local copy; "
                       "aggregates only, raw rows not redistributed",
            "listings": int(len(d)), "train": int(len(tr)), "test": int(len(te)),
            "adult_definition_months_ge": ADULT_MONTHS,
            "rates": "listing-based unless labelled animals/quantity-weighted",
            "generated_by": "04_competition_data.py",
            "sample_bias": ("Adoption-platform listings by self-selected rescuers over an "
                            "unknown period, not a census of Malaysian stray cats. Cats that "
                            "are never caught, never listed, or listed elsewhere are absent; "
                            "friendly, young, urban, photographed cats are over-represented."),
        },
        "encoding_checks": checks, "composition": composition, "cat_age": cat_age,
        "care_rates": care_rates, "sterilization_gap": gap, "states": states_out,
        "rescuers": rescuers, "fee_and_quantity": fee_qty,
        "adoption_speed": adoption, "description_keywords_cats": keywords,
        "cannot_support": [
            "seasonality or kitten-season timing (no date field at all)",
            "annual intake/listing flow or growth (unknown accumulation period)",
            "Malaysian stray population size, density, or colony size (Quantity is a listing, not a colony)",
            "population-model parameters: litter rate, survival, mortality, migration, carrying capacity",
            "sterilisation cost (Fee is the adoption fee) or willingness to pay / donate",
            "causal effect of sterilisation on adoption speed",
            "sub-state location, colony sites, or distance to clinics (State only)",
            "rescuer identity type (individual vs shelter) or lifetime workload",
            "current conditions: the underlying listings are from the 2019-era dataset",
        ],
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    pct = lambda x: f"{100*x:.1f}%"
    print(f"listings {len(d)} (train {len(tr)} + test {len(te)}), animals {int(d.Quantity.sum())}")
    print("cats", composition["combined"]["cats"])
    print("kitten <6m listings", pct(cat_age["kitten_lt6m"]["listing_share"]),
          "animals", pct(cat_age["kitten_lt6m"]["animal_share"]))
    for g in ["all_cats", "adult_cats", "adult_female"]:
        s = care_rates[g]["sterilized"]
        print(g, "sterilized yes", pct(s["yes_share_all"]), "no", pct(s["no_share_all"]),
              "not sure", pct(s["not_sure_share"]), "| yes/known", pct(s["yes_share_known"]))
    print("gap confirmed", gap["adult_female_confirmed_unsterilized"],
          gap["counterfactual_one_year_confirmed_only"])
    print("Selangor+KL", states_out["selangor_plus_kuala_lumpur"])
    print("rescuers", rescuers["rescuers_total"], "1-listing", pct(rescuers["share_rescuers_1_listing"]))
    for b in buckets:
        print("  rescuer", b["listings_per_rescuer_in_dataset"],
              "adult cat sterilized", pct(b["adult_cat_sterilized"]["yes_share_all"]))
    print("fee free", pct(fee_qty["cat_fee_rm"]["free_share"]),
          "paid median RM", fee_qty["cat_fee_rm"]["paid_median"])
    print("speed4 kitten/adult", adoption["by_age"]["lt6m"]["share_slowest_4"],
          adoption["by_sterilized_adult"])
    print("wrote", OUT)


if __name__ == "__main__":
    main()
