"""Load validated CSVs into a DuckDB database and run the SQL question files."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import duckdb
import pandas as pd

from . import config as C


def load(raw_dir: Path, db_path: Path | str = ":memory:") -> duckdb.DuckDBPyConnection:
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        Path(db_path).unlink(missing_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute((C.SQL_DIR / "schema.sql").read_text())
    as_of = date.fromisoformat((raw_dir / "AS_OF.txt").read_text().strip())
    con.execute("INSERT INTO params VALUES (?, ?)", [as_of, C.last_complete_month(as_of)])
    for t in ["accounts", "account_months", "cancellations"]:
        con.execute(f"INSERT INTO {t} SELECT * FROM read_csv(?, header=true, auto_detect=true)",
                    [str(raw_dir / f"{t}.csv")])
    return con


def question_files() -> list[Path]:
    return sorted((C.SQL_DIR / "questions").glob("q*.sql"))


def run_question(con: duckdb.DuckDBPyConnection, path: Path) -> pd.DataFrame:
    return con.execute(path.read_text()).df()


def run_all(con: duckdb.DuckDBPyConnection, out_dir: Path | None = None) -> dict[str, pd.DataFrame]:
    res = {}
    for p in question_files():
        df = run_question(con, p)
        res[p.stem] = df
        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            df.to_csv(out_dir / f"{p.stem}.csv", index=False)
    return res
