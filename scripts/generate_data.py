"""Regenerate committed fictional instruments using seed 20261217."""

import random
from pathlib import Path

import pandas as pd

rng = random.Random(20261217)
rows = []
for symbol, initial in [("CREST_A", 100.0), ("CREST_B", 125.0)]:
    price = initial
    for date in pd.bdate_range("2025-01-02", "2025-12-31"):
        price *= 1 + rng.gauss(0.0003, 0.011)
        rows.append(
            [date.strftime("%Y-%m-%d"), symbol, round(price, 4), rng.randint(10000, 100000), "GBP"]
        )
Path("data").mkdir(exist_ok=True)
pd.DataFrame(rows, columns=["date", "symbol", "close", "volume", "currency"]).to_csv(
    "data/demo.csv", index=False
)
