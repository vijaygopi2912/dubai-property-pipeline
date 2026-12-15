"""Draw every picture in the docs from the published sample outputs, and write the key numbers."""
import csv
from collections import Counter
from pathlib import Path
from statistics import fmean, median

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs/sample"
IMAGES = ROOT / "docs/images"
VOLUME, PRICE, MIX = "#f47230", "#257de0", "#9c9c9c"
INK, MUTED, GRID = "#191919", "#666666", "#e7e7e7"
NOTE = "Simulated data. Invented areas and sales; says nothing about the real Dubai market."

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": GRID, "axes.spines.top": False,
    "axes.spines.right": False, "axes.spines.left": False, "ytick.left": False, "axes.axisbelow": True,
})


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save(fig, name, title, subtitle):
    height = fig.get_figheight()
    fig.suptitle(title, x=0.02, y=1 - 0.12 / height, ha="left", va="top", fontsize=14, fontweight="bold")
    fig.text(0.02, 1 - 0.48 / height, subtitle, ha="left", va="top", color=MUTED, fontsize=10)
    fig.text(0.02, 0.08 / height, NOTE, ha="left", va="bottom", color=MUTED, fontsize=8.5)
    fig.tight_layout(rect=(0.01, 0.3 / height, 0.99, 1 - 0.8 / height))
    fig.savefig(IMAGES / f"{name}.png", dpi=150, facecolor="white")
    plt.close(fig)


def pct(x, digits=1):
    return f"{x * 100:+.{digits}f}%"


def growth_split(areas):
    areas = sorted(areas, key=lambda a: a["value_change_aed"])
    fig, ax = plt.subplots(figsize=(10, 6))
    for y, a in enumerate(areas):
        right = left = 0
        for key, color in [("volume_effect_aed", VOLUME), ("price_effect_aed", PRICE), ("mix_effect_aed", MIX)]:
            value = a[key] / 1e6
            ax.barh(y, value, left=right if value > 0 else left, color=color, height=0.6, edgecolor="white", lw=1.5)
            right, left = right + max(value, 0), left + min(value, 0)
        total = a["value_change_aed"] / 1e6
        ax.plot(total, y, "D", color=INK, ms=6, mec="white")
        ax.text(right + 4, y, f"{total:+.0f}m  ({pct(a['value_change'], 0)})", va="center")
    ax.set_yticks(range(len(areas)), [a["area"] for a in areas])
    ax.axvline(0, color=MUTED, lw=1)
    ax.grid(axis="x", color=GRID)
    ax.set_xlim(right=ax.get_xlim()[1] * 1.15)
    ax.set_xlabel("Change in sales value, million AED")
    marks = [plt.Rectangle((0, 0), 1, 1, color=c) for c in (VOLUME, PRICE, MIX)]
    marks.append(plt.Line2D([], [], marker="D", color=INK, lw=0))
    ax.legend(marks, ["More or fewer sales", "Higher or lower prices", "Different homes sold", "Total change"],
              loc="lower right", frameon=False)
    growing = [a for a in areas if a["value_change_aed"] > 0]
    volume_led = sum(a["main_driver"] == "more sales" for a in growing)
    save(fig, "growth_split",
         f"Sales value grew in {len(growing)} of {len(areas)} areas; more sales was the main reason in {volume_led}",
         "Latest 12 full months compared with the 12 months before")


def like_for_like(areas, truth):
    areas = sorted(areas, key=lambda a: truth[a["area"]])
    miss = {k: fmean(abs(a[k] - truth[a["area"]]) for a in areas)
            for k in ("median_price_change", "like_for_like_price_change")}
    fig, ax = plt.subplots(figsize=(10, 5.6))
    for y, a in enumerate(areas):
        plain, fair, true = (100 * v for v in
                             (a["median_price_change"], a["like_for_like_price_change"], truth[a["area"]]))
        ax.plot([min(plain, fair, true), max(plain, fair, true)], [y, y], color=GRID, lw=3, zorder=1)
        ax.scatter(plain, y, color=MIX, s=70, zorder=3, label="Plain median" if y == 0 else None)
        ax.scatter(fair, y, color=PRICE, s=70, zorder=4, label="Like-for-like" if y == 0 else None)
        ax.scatter(true, y, color=INK, marker="|", s=260, lw=2.5, zorder=5, label="True answer" if y == 0 else None)
        ax.text(17.5, y, f"{plain:+.1f}%", va="center", ha="right", color=MUTED)
        ax.text(20, y, f"{fair:+.1f}%", va="center", ha="right")
        ax.text(22.5, y, f"{true:+.1f}%", va="center", ha="right", fontweight="bold")
    for x, label in [(17.5, "plain"), (20, "like-for-\nlike"), (22.5, "true")]:
        ax.text(x, len(areas) - 0.4, label, ha="right", va="bottom", color=MUTED, fontsize=9)
    ax.set_yticks(range(len(areas)), [a["area"] for a in areas])
    ax.set_xlim(-8, 22.8)
    ax.set_xticks(range(-6, 15, 2))
    ax.axvline(0, color=MUTED, lw=1)
    ax.set_xlabel("Price change over 12 months, %")
    ax.legend(loc="upper left", frameon=False, bbox_to_anchor=(0, 1.0))
    better, worse = sorted(miss, key=miss.get)
    names = {"median_price_change": "plain median", "like_for_like_price_change": "like-for-like"}
    save(fig, "like_for_like",
         f"Average miss on price change: {names[better]} {miss[better] * 100:.1f} points, "
         f"{names[worse]} {miss[worse] * 100:.1f}",
         "The simulation's true price change is known, so the method can be marked")
    return miss


def price_and_sales(areas):
    areas = sorted(areas, key=lambda a: a["median_price_current"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 5.6), sharey=True)
    panels = [("median_price", "Median price, AED per sq.m", PRICE), ("sales", "Number of home sales", VOLUME)]
    for ax, (key, label, color) in zip(axes, panels):
        for y, a in enumerate(areas):
            before, now = a[f"{key}_previous"], a[f"{key}_current"]
            ax.barh(y, now, color=color, height=0.6)
            ax.plot([before, before], [y - 0.38, y + 0.38], color=INK, lw=2)
            ax.text(max(now, before) * 1.02, y, f"{now:,.0f}", va="center")
        ax.set_xlabel(label)
        ax.set_xlim(right=ax.get_xlim()[1] * 1.08)
        ax.grid(axis="x", color=GRID)
        ax.legend([plt.Rectangle((0, 0), 1, 1, color=color), plt.Line2D([], [], color=INK, lw=2)],
                  ["Latest 12 months", "12 months before"], frameon=False, loc="upper center",
                  bbox_to_anchor=(0.5, 1.1), ncols=2)
    axes[0].set_yticks(range(len(areas)), [a["area"] for a in areas])
    top, busiest = areas[-1], max(areas, key=lambda a: a["sales_current"])
    save(fig, "price_and_sales",
         f"{top['area'].title()} has the highest prices; {busiest['area'].title()} has the most sales",
         "Colored bar: latest 12 full months. Black line: the 12 months before")


def bridge(area):
    start, end = area["value_previous_aed"] / 1e6, area["value_current_aed"] / 1e6
    parts = [("More\nsales", area["volume_effect_aed"] / 1e6, VOLUME),
             ("Higher\nprices", area["price_effect_aed"] / 1e6, PRICE),
             ("Different\nhomes sold", area["mix_effect_aed"] / 1e6, MIX)]
    fig, ax = plt.subplots(figsize=(9, 5.4))
    ax.bar(0, start, color="#c2c2c2", width=0.6)
    ax.text(0, start + 8, f"{start:.0f}m", ha="center", fontweight="bold")
    level = start
    for x, (_, value, color) in enumerate(parts, start=1):
        ax.bar(x, value, bottom=level, color=color, width=0.6)
        ax.plot([x - 0.7, x + 0.3], [level, level], color=MUTED, lw=1)
        ax.text(x, max(level, level + value) + 8, f"{value:+.0f}m", ha="center", fontweight="bold")
        level += value
    ax.plot([3.3, 4.3], [level, level], color=MUTED, lw=1)
    ax.bar(4, end, color="#c2c2c2", width=0.6)
    ax.text(4, end + 8, f"{end:.0f}m", ha="center", fontweight="bold")
    ax.set_xticks(range(5), ["12 months\nbefore", *(p[0] for p in parts), "Latest\n12 months"])
    ax.tick_params(axis="x", length=0, labelcolor=INK)
    ax.set_yticks([])
    share = area["volume_effect_aed"] / area["value_change_aed"]
    save(fig, "growth_bridge",
         f"{area['area'].title()}: {share:.0%} of the extra sales value came from more sales",
         "Home sales value, million AED. Each block is one step of the split")


def mix_example(area, sales):
    """The area where the plain median and the like-for-like change disagree most."""
    rows = [s for s in sales if s["area"] == area["area"]]
    count = Counter((s["home_type"], s["period"]) for s in rows)
    size = Counter(s["period"] for s in rows)
    prices = {}
    for s in rows:
        prices.setdefault((s["home_type"], s["period"]), []).append(float(s["price_per_sqm"]))
    types = [t for t in {s["home_type"] for s in rows} if min(count[t, "previous"], count[t, "current"]) >= 5]
    types.sort(key=lambda t: median(prices[t, "previous"]))
    fig, axes = plt.subplots(1, 2, figsize=(12, 7.5), sharey=True)
    for y, t in enumerate(types):
        before, now = (100 * count[t, p] / size[p] for p in ("previous", "current"))
        axes[0].barh(y + 0.2, before, color="#c2c2c2", height=0.36)
        axes[0].barh(y - 0.2, now, color=VOLUME, height=0.36)
        axes[0].text(before + 0.3, y + 0.2, f"{before:.0f}%", va="center", color=MUTED, fontsize=9)
        axes[0].text(now + 0.3, y - 0.2, f"{now:.0f}%", va="center", fontsize=9)
        before, now = (median(prices[t, p]) for p in ("previous", "current"))
        axes[1].plot([before, now], [y, y], color=GRID, lw=3, zorder=1)
        axes[1].scatter(before, y, color="#c2c2c2", s=60, zorder=2)
        axes[1].scatter(now, y, color=PRICE, s=60, zorder=3)
        axes[1].text(max(before, now) + 120, y, pct(now / before - 1), va="center", fontsize=9)
    axes[0].set_yticks(range(len(types)), [t.replace(" | ", ", ") for t in types])
    axes[0].set_xlabel("Share of sales: before (gray), latest (orange)")
    axes[1].set_xlabel("Median AED per sq.m: before (gray), latest (blue)")
    axes[1].grid(axis="x", color=GRID)
    axes[1].set_xlim(right=axes[1].get_xlim()[1] + 500)
    save(fig, "mix_example",
         f"{area['area'].title()}: plain median {pct(area['median_price_change'])}, "
         f"but the same types of homes {pct(area['like_for_like_price_change'])}",
         "Home types with at least 5 sales in both years, cheapest per sq.m at the bottom")


def before_after():
    """Real rows from the sample: the same five transactions as received and as cleaned."""
    raw = [r for p in sorted((ROOT / "data/sample").glob("*.csv")) for r in read(p)]
    clean = {r["transaction_number"]: r for r in read(OUT / "mart_sales.csv")}
    versions = {}
    for r in raw:
        if r["Transaction Number"] in clean:
            versions.setdefault(r["Transaction Number"], []).append(r)
    corrected = next(v for v in versions.values() if v[0]["Amount"] != v[-1]["Amount"])
    repeated = next(v for v in versions.values() if len(v) == 2 and v[0] == v[1])
    untidy = next(v for v in versions.values() if len(v) == 1 and v[0]["Area"] != v[0]["Area"].strip())
    shouting = next(v for v in versions.values() if len(v) == 1 and v[0]["Area"].isupper())
    groups = [corrected, repeated, untidy, shouting]
    left = [[r["Transaction Number"], r["Transaction Date"], f"'{r['Area']}'", f"{int(r['Amount']):,}",
             r["Transaction Size (sq.m)"]] for g in groups for r in g]
    right = [[c["transaction_number"], c["transaction_date"], c["area"], f"{float(c['amount_aed']):,.0f}",
              f"{float(c['price_per_sqm']):,.0f}"] for c in (clean[g[0]["Transaction Number"]] for g in groups)]
    fig, axes = plt.subplots(1, 2, figsize=(14, 3.9))
    for ax, rows, heads, name in [
        (axes[0], left, ["Number", "Date", "Area", "Amount", "Size"], "BEFORE: rows in the files"),
        (axes[1], right, ["Number", "Date", "Area", "Amount", "AED per sq.m"], "AFTER: one clean row each"),
    ]:
        ax.axis("off")
        ax.set_title(name, loc="left", fontsize=11, fontweight="bold")
        table = ax.table(cellText=rows, colLabels=heads, loc="upper center", cellLoc="left", colLoc="left")
        table.auto_set_font_size(False)
        table.set_fontsize(9.5)
        table.scale(1, 1.8)
        for (row, _), cell in table.get_celld().items():
            cell.set_edgecolor(GRID)
            if row == 0:
                cell.set_text_props(fontweight="bold")
    for row in (1, 2):
        axes[0].tables[0][row, 3].set_facecolor("#fde3d6")
        axes[0].tables[0][row + 2, 0].set_facecolor("#fde3d6")
    axes[0].tables[0][5, 2].set_facecolor("#fde3d6")
    axes[0].tables[0][6, 2].set_facecolor("#fde3d6")
    save(fig, "before_after", "Repeats, corrections and untidy names become one clean row per sale",
         "Shaded: a corrected amount, a repeated row, and two untidy area names")


def recap(areas, miss, rows_in):
    total = {k: sum(a[k] for a in areas) for k in
             ("value_change_aed", "volume_effect_aed", "price_effect_aed", "mix_effect_aed",
              "value_previous_aed", "sales_previous", "sales_current")}
    drivers = Counter(a["main_driver"] for a in areas)
    boxes = [
        ("1. Files in", f"{rows_in:,} rows in 3 files\nRepeats and corrections included"),
        ("2. Checks", "Bad rows stop the run\nand write an alert"),
        ("3. One clean table", f"{total['sales_previous'] + total['sales_current']:,.0f} home sales\nin 24 months, {len(areas)} areas"),
        ("4. Fair price test", f"Same area, same type of home.\nAverage miss {miss['like_for_like_price_change'] * 100:.1f} points;\nplain median {miss['median_price_change'] * 100:.1f}"),
        ("5. Split the growth", f"Value {pct(total['value_change_aed'] / total['value_previous_aed'])}\n"
                                f"Sales {total['volume_effect_aed'] / 1e6:+,.0f}m, prices {total['price_effect_aed'] / 1e6:+,.0f}m,\n"
                                f"mix {total['mix_effect_aed'] / 1e6:+,.0f}m AED"),
        ("6. Answer", f"More sales was the main\nreason in {drivers['more sales']} of {len(areas)} areas;\nhigher prices in {drivers['higher prices']}"),
    ]
    fig, ax = plt.subplots(figsize=(12, 6.4))
    ax.set(xlim=(0, 3), ylim=(0, 2))
    ax.axis("off")
    for i, (head, body) in enumerate(boxes):
        x, y = i % 3, 1 - i // 3
        answer = i == len(boxes) - 1
        ax.add_patch(plt.Rectangle((x + 0.05, y + 0.1), 0.85, 0.8, fc="#cce3fd" if answer else "#f4f4f4", ec="none"))
        ax.text(x + 0.12, y + 0.78, head, fontsize=14, fontweight="bold", va="top")
        ax.text(x + 0.12, y + 0.55, body, fontsize=11.5, va="top", linespacing=1.5)
        if x < 2:
            ax.annotate("", (x + 1.04, y + 0.5), (x + 0.91, y + 0.5), arrowprops={"arrowstyle": "->", "color": MUTED})
    save(fig, "recap", "The whole project on one page", "Read left to right, top row first")
    return total, drivers


def main():
    IMAGES.mkdir(parents=True, exist_ok=True)
    text = {"area", "is_simulated", "previous_start", "current_start", "period_end", "main_driver", "has_few_sales"}
    areas = [{k: v if k in text else float(v) for k, v in a.items()} for a in read(OUT / "mart_area_growth.csv")]
    if any(a["is_simulated"] != "true" for a in areas):
        raise SystemExit("These charts are labelled simulated and must not be drawn from real data.")
    sales = read(OUT / "mart_sales.csv")
    truth = {r["area"]: float(r["true_price_change"]) for r in read(ROOT / "data/sample_truth.csv")}
    rows_in = sum(len(read(p)) for p in (ROOT / "data/sample").glob("*.csv"))

    growth_split(areas)
    miss = like_for_like(areas, truth)
    price_and_sales(areas)
    bridge(max(areas, key=lambda a: a["value_change_aed"]))
    mix_example(max(areas, key=lambda a: abs(a["median_price_change"] - a["like_for_like_price_change"])), sales)
    before_after()
    total, drivers = recap(areas, miss, rows_in)

    closer = sum(abs(a["like_for_like_price_change"] - truth[a["area"]])
                 < abs(a["median_price_change"] - truth[a["area"]]) for a in areas)
    lines = ["# Key numbers (simulated data)", "", "Written by `scripts/make_charts.py`. The docs quote these.", "",
             f"- Rows in the three sample files: {rows_in:,}",
             f"- Home sales compared: {total['sales_previous']:,.0f} before, {total['sales_current']:,.0f} latest",
             f"- Sales value change, all areas: {total['value_change_aed'] / 1e6:+,.0f}m AED "
             f"({pct(total['value_change_aed'] / total['value_previous_aed'])})",
             *(f"- {name} effect, all areas: {total[key] / 1e6:+,.0f}m AED" for name, key in
               [("Volume", "volume_effect_aed"), ("Price", "price_effect_aed"), ("Mix", "mix_effect_aed")]),
             *(f"- Areas where the main driver is \"{name}\": {n}" for name, n in drivers.items()),
             f"- Average miss against the true price change: like-for-like "
             f"{miss['like_for_like_price_change'] * 100:.2f} points, plain median {miss['median_price_change'] * 100:.2f}",
             f"- Like-for-like was the closer of the two in {closer} of {len(areas)} areas",
             "", "| Area | Sales before | Sales latest | Value change | Plain median | Like-for-like | True price | "
             "Volume AED m | Price AED m | Mix AED m | Main driver | Few sales |",
             "|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|---|"]
    for a in areas:
        lines.append(
            f"| {a['area'].title()} | {a['sales_previous']:.0f} | {a['sales_current']:.0f} | {pct(a['value_change'])} | "
            f"{pct(a['median_price_change'])} | {pct(a['like_for_like_price_change'])} | {pct(truth[a['area']])} | "
            f"{a['volume_effect_aed'] / 1e6:+.1f} | {a['price_effect_aed'] / 1e6:+.1f} | {a['mix_effect_aed'] / 1e6:+.1f} | "
            f"{a['main_driver']} | {'yes' if a['has_few_sales'] == 'true' else 'no'} |")
    (OUT / "key_numbers.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
