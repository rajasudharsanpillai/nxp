import json
import shutil
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import pandas as pd


def load_json_file(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text())


def list_bronze_files(base_dir: Path, stream_name: str) -> List[Path]:
    root = base_dir / stream_name
    return sorted(root.rglob("*.json")) if root.exists() else []


def parse_datetime(datetime_str: str) -> pd.Timestamp:
    return pd.to_datetime(datetime_str, utc=True)


def flows_history_to_dataframe(records: Iterable[Dict[str, Any]]) -> pd.DataFrame:
    rows: List[Dict[str, Any]] = []
    for record in records:
        zone = record.get("zone", "FR")
        ingested_at = record.get("ingested_at")
        request_meta = record.get("request", {})
        raw = record["data"]
        for item in raw.get("history", []):
            flow_dt = parse_datetime(item["datetime"])
            for direction in ("import", "export"):
                for counterparty_zone, mw in item.get(direction, {}).items():
                    rows.append(
                        {
                            "flow_datetime": flow_dt,
                            "date": flow_dt.date(),
                            "year": flow_dt.year,
                            "month": flow_dt.month,
                            "day": flow_dt.day,
                            "zone": zone,
                            "direction": direction,
                            "counterparty_zone": counterparty_zone,
                            "mw": float(mw),
                            "source_url": request_meta.get("url"),
                            "ingested_at": ingested_at,
                        }
                    )
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.drop_duplicates(subset=["flow_datetime", "zone", "direction", "counterparty_zone"])
    return df.sort_values(["flow_datetime", "direction", "counterparty_zone"]).reset_index(drop=True)


def mix_past_to_dataframe(records: Iterable[Dict[str, Any]]) -> pd.DataFrame:
    rows: List[Dict[str, Any]] = []
    for record in records:
        zone = record.get("zone", "FR")
        ingested_at = record.get("ingested_at")
        request_meta = record.get("request", {})
        raw = record["data"]
        for item in raw.get("data", []):
            mix_dt = parse_datetime(item["datetime"])
            for fuel, mw in item.get("mix", {}).items():
                if isinstance(mw, dict):
                    for sub_key, sub_mw in mw.items():
                        rows.append(
                            {
                                "mix_datetime": mix_dt,
                                "date": mix_dt.date(),
                                "year": mix_dt.year,
                                "month": mix_dt.month,
                                "day": mix_dt.day,
                                "zone": zone,
                                "fuel": f"{fuel}.{sub_key}",
                                "mw": float(sub_mw) if sub_mw is not None else None,
                                "is_estimated": item.get("isEstimated"),
                                "estimation_method": item.get("estimationMethod"),
                                "source_url": request_meta.get("url"),
                                "ingested_at": ingested_at,
                            }
                        )
                else:
                    rows.append(
                        {
                            "mix_datetime": mix_dt,
                            "date": mix_dt.date(),
                            "year": mix_dt.year,
                            "month": mix_dt.month,
                            "day": mix_dt.day,
                            "zone": zone,
                            "fuel": fuel,
                            "mw": float(mw) if mw is not None else None,
                            "is_estimated": item.get("isEstimated"),
                            "estimation_method": item.get("estimationMethod"),
                            "source_url": request_meta.get("url"),
                            "ingested_at": ingested_at,
                        }
                    )
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.drop_duplicates(subset=["mix_datetime", "zone", "fuel"])
    return df.sort_values(["mix_datetime", "fuel"]).reset_index(drop=True)


def write_parquet_and_delta(df: pd.DataFrame, parquet_dir: Path, delta_dir: Path, partition_by: Optional[List[str]] = None) -> None:
    safe_df = df.copy()
    if "date" in safe_df.columns:
        safe_df["date"] = pd.to_datetime(safe_df["date"], utc=True).dt.normalize()
    for datetime_col in ["flow_datetime", "mix_datetime"]:
        if datetime_col in safe_df.columns:
            safe_df[datetime_col] = pd.to_datetime(safe_df[datetime_col], utc=True)

    if parquet_dir.exists():
        shutil.rmtree(parquet_dir)
    parquet_dir.mkdir(parents=True, exist_ok=True)

    if delta_dir.exists():
        shutil.rmtree(delta_dir)
    delta_dir.mkdir(parents=True, exist_ok=True)

    if partition_by:
        safe_df.to_parquet(parquet_dir, index=False, partition_cols=partition_by)
    else:
        safe_df.to_parquet(parquet_dir / "data.parquet", index=False)
    from deltalake.writer import write_deltalake

    write_deltalake(delta_dir, safe_df, partition_by=partition_by or [], mode="overwrite")


def build_silver_flows(base_dir: Path, output_dir: Path) -> pd.DataFrame:
    records = [load_json_file(path) for path in list_bronze_files(base_dir, "flows")]
    df = flows_history_to_dataframe(records)
    if df.empty:
        return df
    write_parquet_and_delta(
        df,
        output_dir / "flows" / "parquet",
        output_dir / "flows" / "delta",
        partition_by=["year", "month", "day"],
    )
    return df


def build_silver_mix(base_dir: Path, output_dir: Path) -> pd.DataFrame:
    records = [load_json_file(path) for path in list_bronze_files(base_dir, "mix")]
    df = mix_past_to_dataframe(records)
    if df.empty:
        return df
    write_parquet_and_delta(
        df,
        output_dir / "mix" / "parquet",
        output_dir / "mix" / "delta",
        partition_by=["year", "month", "day"],
    )
    return df


def load_silver_table(table_dir: Path) -> pd.DataFrame:
    return pd.read_parquet(table_dir) if table_dir.exists() else pd.DataFrame()
