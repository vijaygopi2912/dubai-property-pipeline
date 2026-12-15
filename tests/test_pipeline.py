"""End-to-end checks on tiny made-up files. Each test gets its own empty database."""
import csv
import subprocess
import sys
from datetime import date
from pathlib import Path

import duckdb
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import Run  # noqa: E402

with next((ROOT / "data/sample").glob("*.csv")).open(encoding="utf-8") as f:
    HEADER = next(csv.reader(f))


def sale(number, when, amount, size=100, area="Area A", rooms="2 B/R"):
    row = dict.fromkeys(HEADER, "") | {
        "Transaction Number": number, "Transaction Date": when.strftime("%d-%m-%Y"),
        "Transaction Type": "Sales", "Registration type": "Ready", "Usage": "Residential",
        "Area": area, "Property Type": "Unit", "Property Sub Type": "Flat",
        "Amount": amount, "Transaction Size (sq.m)": size, "Room(s)": rooms,
    }
    return list(row.values())


def two_years(per_month=1, start=date(2024, 12, 1)):
    """One simple sale or more on the last days of every month for 24 months."""
    rows = []
    for t in range(24):
        month = date(start.year + (start.month - 1 + t) // 12, (start.month - 1 + t) % 12 + 1, 1)
        for i in range(per_month):
            rows.append(sale(f"T-{t:02d}-{i}", month.replace(day=1 if i == 0 else 28), 1_000_000))
    rows.append(sale("T-LAST", date(2026, 11, 30), 1_000_000))
    return rows


class Pipeline:
    def __init__(self, folder, monkeypatch):
        self.folder, self.inbox = folder, folder / "inbox"
        self.inbox.mkdir()
        monkeypatch.setenv("PIPELINE_WORKSPACE", str(folder))
        monkeypatch.setenv("AS_OF_DATE", "2026-12-15")

    def add(self, name, rows, header=HEADER):
        with (self.inbox / name).open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerows([header, *rows])

    def run(self, step="run"):
        command = [sys.executable, "pipeline.py", step, "--source", str(self.inbox)]
        return subprocess.run(command, cwd=ROOT, capture_output=True, text=True).returncode

    def query(self, sql):
        with duckdb.connect(str(self.folder / "warehouse/real.duckdb")) as con:
            return con.execute(sql).fetchall()

    def published(self):
        return {p.name: p.read_bytes() for p in (self.folder / "outputs/real").glob("*")}

    def alerts(self):
        return "\n".join(p.read_text(encoding="utf-8") for p in (self.folder / "alerts").glob("*.md"))


@pytest.fixture
def pipeline(tmp_path, monkeypatch):
    return Pipeline(tmp_path, monkeypatch)


def test_rerunning_the_same_rows_adds_no_duplicates(pipeline):
    pipeline.add("2026-12-01.csv", two_years())
    assert pipeline.run() == 0
    before = pipeline.query("select * from fct_transactions order by transaction_number")
    assert len(before) == 25

    assert pipeline.run("detect") == 99  # the same file is recognised and skipped
    assert pipeline.run() == 0

    pipeline.add("2026-12-02.csv", two_years())  # the same rows under a new name
    assert pipeline.run() == 0
    assert pipeline.query("select count(*) from fct_transactions") == [(25,)]


def test_corrections_update_and_old_files_cannot_undo_them(pipeline):
    amount = "select amount_aed::int from fct_transactions where transaction_number = 'T-05-0'"
    pipeline.add("2026-12-01.csv", two_years())
    assert pipeline.run() == 0
    pipeline.add("2026-12-05.csv", [sale("T-05-0", date(2025, 5, 1), 1_200_000)])
    assert pipeline.run() == 0
    assert pipeline.query(amount) == [(1_200_000,)]

    pipeline.add("2026-11-01.csv", [sale("T-05-0", date(2025, 5, 1), 900_000)])  # older file, loaded late
    assert pipeline.run() == 0
    assert pipeline.query(amount) == [(1_200_000,)]
    assert pipeline.query("select count(*) from fct_transactions") == [(25,)]


@pytest.mark.parametrize(
    "rows, failed_test",
    [
        ([sale("B-1", date(2026, 12, 1), 1), sale("B-1", date(2026, 12, 1), 2)], "no_duplicates_within_a_file"),
        ([sale("B-1", date(2026, 12, 1), -5)], "no_impossible_sales"),
        ([sale("B-1", date(2026, 12, 1), 5, size=0)], "no_impossible_sales"),
        ([sale("B-1", date(2031, 1, 1), 5)], "no_impossible_sales"),
        ([sale("B-1", date(2026, 12, 1), 5, area="")], "sales_have_an_area"),
    ],
    ids=["duplicate", "negative price", "zero size", "future date", "no area"],
)
def test_bad_file_changes_nothing_and_writes_an_alert(pipeline, rows, failed_test):
    pipeline.add("2026-12-01.csv", two_years())
    assert pipeline.run() == 0
    published = pipeline.published()

    pipeline.add("2026-12-12.csv", rows)
    assert pipeline.run() == 1
    assert pipeline.published() == published
    assert pipeline.query("select count(*) from fct_transactions") == [(25,)]
    assert failed_test in pipeline.alerts()


def test_missing_column_stops_the_run(pipeline):
    pipeline.add("2026-12-01.csv", [row[1:] for row in two_years()], header=HEADER[1:])
    assert pipeline.run() == 1
    assert "missing columns: transaction_number" in pipeline.alerts()


def test_real_and_simulated_files_stay_apart(pipeline):
    pipeline.add("2026-12-01_SIMULATED.csv", two_years())
    assert pipeline.run() == 1
    assert "must stay apart" in pipeline.alerts()
    assert Run("data/real/may").name == Run(str(pipeline.inbox)).name == "real"
    assert Run("data/sample").name == Run("data/bad").name == "sample"


def test_stale_data_is_not_published(pipeline, monkeypatch):
    monkeypatch.setenv("AS_OF_DATE", "2027-06-01")
    pipeline.add("2026-12-01.csv", two_years())
    assert pipeline.run() == 1
    assert pipeline.published() == {}
    assert "sales_are_fresh" in pipeline.alerts()


def test_change_in_mix_is_not_reported_as_a_price_rise(pipeline):
    """Prices never move. Only the share of expensive studios grows, and sales double."""
    rows = []
    for year, (studios, flats) in enumerate([(10, 30), (60, 20)]):
        for i in range(studios + flats):
            when = date(2024 + year, 12, 1) if i % 2 else date(2025 + year, 11, 30)
            studio = i < studios
            price, size = (20_000, 40) if studio else (10_000, 100)
            rows.append(sale(f"M-{year}-{i}", when, price * size, size, rooms="Studio" if studio else "2 B/R"))
    pipeline.add("2026-12-01.csv", rows)
    assert pipeline.run() == 0
    [(raw, like_for_like, volume, price, mix, change, driver, few)] = pipeline.query(
        "select median_price_change, like_for_like_price_change, volume_effect_aed, price_effect_aed, "
        "mix_effect_aed, value_change_aed, main_driver, has_few_sales from mart_area_growth"
    )
    assert raw == 1.0              # the plain median says prices doubled
    assert like_for_like == 0.0    # the like-for-like comparison says they did not move
    assert price == 0
    assert volume + price + mix == change
    assert driver == "more sales"
    assert few is True             # 40 sales last year is under the 60-sale limit
