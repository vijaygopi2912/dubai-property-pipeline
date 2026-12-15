"""Run the property pipeline: detect -> load -> test -> publish.

    python pipeline.py run                      # simulated sample
    python pipeline.py run --source data/bad    # the broken file: must fail and leave outputs alone
    python pipeline.py run --source data/real   # your own DLD downloads

Airflow calls the same four steps one at a time.
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent
MARTS = ["mart_area_growth", "mart_sales"]
NOTHING_NEW = 99  # Airflow shows a task that exits with 99 as "skipped"
SAMPLE_AS_OF = "2026-12-15"  # the sample never ages, so its freshness test uses a fixed "today"

# The 22 DLD column names, then other spellings accepted for the same column. The second set is
# a best guess at the download's own headers and has not been checked against a real file.
COLUMNS = {
    "transaction_number": [],
    "transaction_date": ["instance_date"],
    "transaction_type": ["group_en"],
    "transaction_sub_type": ["procedure_en"],
    "registration_type": ["is_offplan_en"],
    "is_free_hold": ["is_free_hold_en"],
    "usage": ["usage_en"],
    "area": ["area_en"],
    "property_type": ["prop_type_en"],
    "property_sub_type": ["prop_sb_type_en"],
    "amount": ["trans_value"],
    "transaction_size_sq_m": ["procedure_area"],
    "property_size_sq_m": ["actual_area"],
    "room_s": ["rooms_en"],
    "parking": [],
    "nearest_metro": ["nearest_metro_en"],
    "nearest_mall": ["nearest_mall_en"],
    "nearest_landmark": ["nearest_landmark_en"],
    "no_of_buyer": ["total_buyer"],
    "no_of_seller": ["total_seller"],
    "master_project": ["master_project_en"],
    "project": ["project_en"],
}


class PipelineError(Exception):
    """A problem that must stop the run and write an alert."""


class Run:
    """The folders and settings for one run. Real and simulated data never share a database."""

    def __init__(self, source):
        workspace = Path(os.environ.get("PIPELINE_WORKSPACE", ROOT))
        self.source = (ROOT / source).resolve()
        # outputs/sample is committed to Git, so only the two simulated folders may write there.
        simulated = (ROOT / "data" / "sample", ROOT / "data" / "bad")
        self.name = "sample" if self.source in simulated else "real"
        self.warehouse = workspace / "warehouse" / f"{self.name}.duckdb"
        self.outputs = workspace / "outputs" / self.name
        self.alerts = workspace / "alerts"
        default_as_of = SAMPLE_AS_OF if self.name == "sample" else date.today().isoformat()
        self.as_of = os.environ.get("AS_OF_DATE") or default_as_of
        self.warehouse.parent.mkdir(parents=True, exist_ok=True)

    def connect(self):
        con = duckdb.connect(str(self.warehouse))
        con.execute("create schema if not exists raw")
        con.execute(
            "create table if not exists raw.loaded_files "
            "(source_file varchar, file_hash varchar, row_count bigint, loaded_at timestamp)"
        )
        return con


def new_files(run):
    """CSV files whose exact contents have not been published before, in name order."""
    with run.connect() as con:
        done = set(con.execute("select source_file, file_hash from raw.loaded_files").fetchall())
    files = [(p, hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(run.source.glob("*.csv"))]
    return [(path, digest) for path, digest in files if (path.name, digest) not in done]


def detect(run):
    files = new_files(run)
    print("New files: " + (", ".join(p.name for p, _ in files) or "none"))
    return files


def load(run):
    """Replace the landing table with the new files, every value kept as text."""
    files = new_files(run)
    if not files:
        raise PipelineError(f"No new files in {run.source}")
    misplaced = [p.name for p, _ in files if ("simulated" in p.name.lower()) != (run.name == "sample")]
    if misplaced:
        raise PipelineError(
            "Real and simulated files must stay apart. data/sample and data/bad take only files with "
            f"SIMULATED in the name, and other folders take none of them: {', '.join(misplaced)}"
        )
    with run.connect() as con:
        fields = ", ".join(f"{name} varchar" for name in COLUMNS)
        con.execute(f"create or replace table raw.landing ({fields}, source_file varchar, file_hash varchar)")
        for path, digest in files:
            try:
                rows = con.read_csv(str(path), header=True, all_varchar=True)
                headers = {re.sub(r"[^a-z0-9]+", "_", h.lower()).strip("_"): h for h in rows.columns}
            except duckdb.Error as error:
                raise PipelineError(f"{path.name} could not be read as a CSV: {error}") from error
            found = {
                name: next((headers[h] for h in [name, *others] if h in headers), None)
                for name, others in COLUMNS.items()
            }
            missing = [name for name, header in found.items() if header is None]
            if missing:
                raise PipelineError(f"{path.name} is missing columns: {', '.join(missing)}")
            picked = ", ".join(f'"{header}"' for header in found.values())
            try:
                con.execute(f"insert into raw.landing select {picked}, ?, ? from rows", [path.name, digest])
            except duckdb.Error as error:
                raise PipelineError(f"{path.name} could not be read as a CSV: {error}") from error
            print(f"Loaded {path.name}")


def dbt_build(run, *select):
    """Run dbt models and tests. A failed test stops everything that depends on it."""
    target = run.warehouse.parent / "dbt_target"
    env = {
        **os.environ,
        "WAREHOUSE_PATH": str(run.warehouse),
        "DBT_TARGET_PATH": str(target),
        "DBT_LOG_PATH": str(run.warehouse.parent / "dbt_logs"),
        "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
    }
    results_file = target / "run_results.json"
    results_file.unlink(missing_ok=True)
    command = [
        sys.executable, "-W", "ignore::RuntimeWarning", "-m", "dbt.cli.main", "build", "--project-dir", str(ROOT / "dbt"),
        "--profiles-dir", str(ROOT / "dbt"), "--target", "duckdb",
        "--vars", json.dumps({"as_of_date": run.as_of}), "--select", *select,
    ]
    if subprocess.run(command, env=env).returncode == 0:
        return
    if not results_file.exists():
        raise PipelineError("dbt stopped before running any tests. See the log above.")
    raise PipelineError("\n\n".join(describe_failures(run, results_file)))


def describe_failures(run, results_file):
    """One paragraph per failed check, with up to five of the rows that broke it."""
    lines = []
    with run.connect() as con:
        for result in json.loads(results_file.read_text(encoding="utf-8"))["results"]:
            if result["status"] not in ("fail", "error"):
                continue
            lines.append(f"**{result['unique_id'].split('.')[2]}**: {result['message']}")
            if result["status"] == "fail":
                rows = con.sql(result["compiled_code"])
                examples = [dict(zip(rows.columns, map(str, row))) for row in rows.limit(5).fetchall()]
                lines.append("\n".join(f"- {example}" for example in examples))
    return lines


def test(run):
    """Check the new rows, and only then merge them into the transactions table."""
    dbt_build(run, "+fct_transactions")


def publish(run):
    """Build the marts, test them, and only then replace the published CSV files."""
    dbt_build(run, "fct_transactions+", "--exclude", "fct_transactions")
    run.outputs.mkdir(parents=True, exist_ok=True)
    with run.connect() as con:
        for mart in MARTS:
            draft = run.outputs / f"{mart}.csv.tmp"
            con.sql(f"select * from {mart} order by 1").write_csv(str(draft))
            draft.replace(run.outputs / f"{mart}.csv")
        con.execute(
            "insert into raw.loaded_files "
            "select source_file, file_hash, count(*), current_timestamp from raw.landing group by all"
        )
    print(f"Published to {run.outputs}")


def write_alert(run, step, error):
    run.alerts.mkdir(parents=True, exist_ok=True)
    now = datetime.now()
    path = run.alerts / f"ALERT_{now:%Y%m%d_%H%M%S_%f}_{step}.md"
    files = ", ".join(p.name for p, _ in new_files(run)) or "none"
    path.write_text(
        f"# Pipeline stopped at: {step}\n\n"
        f"- Time: {now:%Y-%m-%d %H:%M:%S}\n- Files in this batch: {files}\n"
        f"- Published outputs: not changed\n\n## Reason\n\n{error}\n",
        encoding="utf-8",
    )
    print(f"\nSTOPPED at {step}. Nothing was published. Alert: {path}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=["run", "detect", "load", "test", "publish"])
    parser.add_argument("--source", default="data/sample", help="folder that holds the CSV files")
    args = parser.parse_args()
    run = Run(args.source)

    if args.step in ("run", "detect") and not detect(run):
        return 0 if args.step == "run" else NOTHING_NEW
    steps = {"load": load, "test": test, "publish": publish}
    for name in steps if args.step == "run" else [args.step]:
        if name not in steps:
            continue
        try:
            steps[name](run)
        except Exception as error:  # any failure must leave an alert behind
            write_alert(run, name, error)
            if not isinstance(error, PipelineError):
                raise
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
