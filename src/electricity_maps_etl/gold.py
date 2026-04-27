from pathlib import Path
from typing import Dict

import pandas as pd

from .silver import write_parquet_and_delta


def build_gold_daily_mix(silver_mix: pd.DataFrame, output_dir: Path) -> pd.DataFrame:
    if silver_mix.empty:
        return silver_mix
    grouped = silver_mix.groupby(["date", "zone", "fuel"], dropna=False, as_index=False)["mw"].sum()
    totals = grouped.groupby(["date", "zone"], as_index=False)["mw"].sum().rename(columns={"mw": "day_total_mw"})
    daily = grouped.merge(totals, on=["date", "zone"], how="left")
    daily["percentage"] = (daily["mw"] / daily["day_total_mw"] * 100).round(4)
    daily["year"] = pd.to_datetime(daily["date"]).dt.year
    daily["month"] = pd.to_datetime(daily["date"]).dt.month
    daily["day"] = pd.to_datetime(daily["date"]).dt.day
    daily = daily.rename(columns={"mw": "mix_mw"})
    write_parquet_and_delta(
        daily,
        output_dir / "daily_mix" / "parquet",
        output_dir / "daily_mix" / "delta",
        partition_by=["year", "month", "day"],
    )
    return daily


def build_gold_net_import_export(silver_flows: pd.DataFrame, output_dir: Path) -> Dict[str, pd.DataFrame]:
    if silver_flows.empty:
        return {"imports": pd.DataFrame(), "exports": pd.DataFrame()}
    pivot = (
        silver_flows.groupby(["date", "zone", "counterparty_zone", "direction"], as_index=False)["mw"].sum()
        .pivot_table(index=["date", "zone", "counterparty_zone"], columns="direction", values="mw", fill_value=0)
        .reset_index()
    )
    pivot.columns.name = None
    pivot = pivot.rename(columns={"export": "exports_mw", "import": "imports_mw"})
    pivot["net_mw"] = pivot.get("imports_mw", 0.0) - pivot.get("exports_mw", 0.0)
    pivot["year"] = pd.to_datetime(pivot["date"]).dt.year
    pivot["month"] = pd.to_datetime(pivot["date"]).dt.month
    pivot["day"] = pd.to_datetime(pivot["date"]).dt.day
    imports = pivot[pivot["imports_mw"] > 0].copy()
    exports = pivot[pivot["exports_mw"] > 0].copy()
    write_parquet_and_delta(
        imports,
        output_dir / "net_imports" / "parquet",
        output_dir / "net_imports" / "delta",
        partition_by=["year", "month", "day"],
    )
    write_parquet_and_delta(
        exports,
        output_dir / "net_exports" / "parquet",
        output_dir / "net_exports" / "delta",
        partition_by=["year", "month", "day"],
    )
    return {"imports": imports, "exports": exports}
