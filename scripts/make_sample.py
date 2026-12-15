"""Create the SIMULATED sample: the DLD column layout, invented areas, invented sales.

Growth for each area is drawn at random from one fixed seed and saved in
data/sample_truth.csv, so the analysis can be marked against a known answer.
"""
import csv
from datetime import date, timedelta
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parents[1] / "data"
HEADER = [
    "Transaction Number", "Transaction Date", "Transaction Type", "Transaction sub type",
    "Registration type", "Is Free Hold?", "Usage", "Area", "Property Type", "Property Sub Type",
    "Amount", "Transaction Size (sq.m)", "Property Size (sq.m)", "Room(s)", "Parking",
    "Nearest Metro", "Nearest Mall", "Nearest Landmark", "No. of Buyer", "No. of Seller",
    "Master Project", "Project",
]
# room label: (typical size in sq.m, price per sq.m relative to a 2-bedroom flat)
FLATS = {"Studio": (40, 1.15), "1 B/R": (70, 1.05), "2 B/R": (110, 1.00), "3 B/R": (155, 0.95)}
VILLAS = {"3 B/R": (200, 0.82), "4 B/R": (290, 0.78), "5 B/R": (400, 0.75)}
START = date(2024, 12, 1)
MONTHS = 24


def month_start(i):
    return date(START.year + (START.month - 1 + i) // 12, (START.month - 1 + i) % 12 + 1, 1)


def logistic(x):
    return 1 / (1 + np.exp(-x))


def make_areas(rng):
    return [
        {
            "area": f"Area {letter}",
            "price": rng.uniform(9_000, 24_000),       # AED per sq.m for a ready 2-bedroom flat
            "sales": rng.uniform(2, 24),               # home sales per month at the start
            "price_growth": rng.normal(0.06, 0.06),    # true change over 12 months
            "volume_growth": rng.normal(0.08, 0.18),
            "villa": rng.normal(-1.5, 0.8),            # share of villas (log-odds) ...
            "villa_shift": rng.normal(0, 0.6),         # ... and how it moves over 12 months
            "off_plan": rng.normal(0, 0.5),
            "off_plan_shift": rng.normal(0, 0.6),
        }
        for letter in "ABCDEFGHIJ"
    ]


def make_row(rng, area, t, number, when):
    villa = rng.random() < logistic(area["villa"] + area["villa_shift"] * t / 12)
    off_plan = rng.random() < logistic(area["off_plan"] + area["off_plan_shift"] * t / 12)
    homes = VILLAS if villa else FLATS
    rooms = list(homes)[rng.choice(len(homes), p=[0.4, 0.4, 0.2] if villa else [0.2, 0.35, 0.3, 0.15])]
    typical_size, relative_price = homes[rooms]
    size = round(typical_size * rng.lognormal(0, 0.12), 2)
    price = area["price"] * relative_price * (1.08 if off_plan else 1) * (1 + area["price_growth"]) ** (t / 12)
    kind = rng.choice(["Sales", "Mortgage", "Gifts"], p=[0.85, 0.12, 0.03])
    usage = "Commercial" if rng.random() < 0.05 else "Residential"
    name = area["area"]
    spelling = rng.random()  # a few untidy area names, for the cleaning step to fix
    name = name.upper() if spelling < 0.03 else f" {name} " if spelling < 0.05 else name
    return [
        number, when.strftime("%d-%m-%Y"), kind,
        {"Sales": "Sale", "Mortgage": "Mortgage Registration", "Gifts": "Grant"}[kind],
        "Off-Plan" if off_plan else "Ready", "Free Hold", usage, name,
        "Villa" if villa else "Unit",
        "Office" if usage == "Commercial" else "Villa" if villa else "Flat",
        round(size * price * rng.lognormal(0, 0.10)), size, size,
        "" if usage == "Commercial" else rooms, int(rng.integers(0, 3)),
        "", "", "", int(rng.integers(1, 3)), int(rng.integers(1, 3)),
        f"Master Project {area['area'][-1]}", f"Project {area['area'][-1]}{rng.integers(1, 5)}",
    ]


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        csv.writer(f, lineterminator="\n").writerows([HEADER, *rows])
    print(f"{path.relative_to(DATA.parent)}: {len(rows)} rows")


def main():
    rng = np.random.default_rng(2026)
    areas = make_areas(rng)
    months, number = [], 0
    for t in range(MONTHS):
        first, days = month_start(t), (month_start(t + 1) - month_start(t)).days
        rows = []
        for area in areas:
            # Divide by the share of rows that are home sales, so "sales" means home sales.
            expected = area["sales"] * (1 + area["volume_growth"]) ** (t / 12) / (0.85 * 0.95)
            for _ in range(rng.poisson(expected)):
                number += 1
                when = first + timedelta(days=int(rng.integers(days)))
                rows.append(make_row(rng, area, t, f"SIM-{number:06d}", when))
        months.append(rows)

    flat = lambda part: [row for rows in part for row in rows]
    first_file, second_file, third_file = flat(months[:12]), flat(months[12:21]), flat(months[21:])
    # The last file repeats August 2026 and corrects five older amounts that were typed 10% too high.
    corrected = [first_file[i].copy() for i in sorted(rng.choice(len(first_file), 5, replace=False))]
    for right in corrected:
        wrong = next(row for row in first_file if row[0] == right[0])
        wrong[10] = round(right[10] * 1.10)
    write(DATA / "sample/2025-12-01_SIMULATED_transactions.csv", first_file)
    write(DATA / "sample/2026-09-01_SIMULATED_transactions.csv", second_file)
    write(DATA / "sample/2026-12-01_SIMULATED_transactions.csv", corrected + months[20] + third_file)

    # Ten new rows, five of them broken on purpose.
    bad = [make_row(rng, areas[i], 24, f"SIM-9{i:05d}", date(2026, 12, 1 + i)) for i in range(10)]
    for row in bad:
        row[2], row[3] = "Sales", "Sale"
    bad[1][0] = bad[0][0]         # same transaction number twice in one file
    bad[3][10] = -bad[3][10]      # negative price
    bad[5][11] = 0                # zero size
    bad[7][1] = "01-01-2031"      # date in the future
    bad[9][7] = ""                # no area
    write(DATA / "bad/2026-12-12_SIMULATED_bad_transactions.csv", bad)

    with (DATA / "sample_truth.csv").open("w", newline="", encoding="utf-8") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["area", "true_price_change", "true_volume_change"])
        out.writerows([a["area"].upper(), round(a["price_growth"], 4), round(a["volume_growth"], 4)] for a in areas)


if __name__ == "__main__":
    main()
