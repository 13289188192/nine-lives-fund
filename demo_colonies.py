"""SYNTHETIC demo colony generator for Nine Lives Fund.

Everything produced here is fictional demonstration data: generic colony
names, an abstract x/y grid (not real coordinates), and invented colony
sizes. It is NOT Malaysian field data and must be labelled as a demo in the
product. In production these rows come from rescuers registering colonies.
"""
import numpy as np
import pandas as pd

def make_colonies(n=18, seed=20261221):
    rng = np.random.default_rng(seed)
    total = rng.integers(8, 46, n)
    female_share = rng.uniform(0.42, 0.58, n)
    females = np.maximum(2, np.round(total * female_share).astype(int))
    already = np.array([rng.integers(0, max(2, f // 3)) for f in females])
    df = pd.DataFrame({
        "colony_id": [f"DEMO-{i+1:02d}" for i in range(n)],
        "name": [f"Demo colony {chr(65+i)}" for i in range(n)],
        "x": np.round(rng.uniform(0, 100, n), 1),      # abstract grid
        "y": np.round(rng.uniform(0, 100, n), 1),
        "cats_total": total,
        "intact_females": females - already,
        "sterilised_females": already,
        # carrying capacity and annual immigration/abandonment are demo
        # assumptions, exposed as editable parameters in the product
        "carrying_capacity": np.round(total * rng.uniform(1.15, 2.4, n)).astype(int),
        "immigrants_per_year": np.round(rng.uniform(0, 4, n), 1),
        "data_status": "SYNTHETIC DEMO - not real field data",
    })
    return df

if __name__ == "__main__":
    from pathlib import Path
    out = Path(__file__).parent / "data/demo_colonies_synthetic.csv"
    df = make_colonies()
    df.to_csv(out, index=False)
    print(df.to_string(index=False))
