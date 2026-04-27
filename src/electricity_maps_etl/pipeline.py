import argparse
import datetime
import json
from pathlib import Path
from typing import Any, Dict

from .config import load_json_config
from .gold import build_gold_daily_mix, build_gold_net_import_export
from .silver import build_silver_flows, build_silver_mix, load_silver_table
from .bronze import fetch_electricity_flows_history, fetch_electricity_mix_past, save_bronze_record


def save_run_metadata(base_dir: Path, metadata: Dict[str, Any]) -> Path:
    run_dir = base_dir / "run_metadata"
    run_dir.mkdir(parents=True, exist_ok=True)
    file_path = run_dir / f"run_{datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.json"
    file_path.write_text(json.dumps(metadata, indent=2))
    return file_path


def load_stage_config(stage_name: str) -> Dict[str, Any]:
    return load_json_config(stage_name)


def build_mix_datetimes(datetime_str: str | None, mix_hours: int) -> list[datetime.datetime]:
    if datetime_str:
        base_dt = datetime.datetime.fromisoformat(datetime_str.replace(" ", "T")).replace(tzinfo=datetime.timezone.utc)
    else:
        base_dt = datetime.datetime.now(datetime.timezone.utc)
    return [base_dt - datetime.timedelta(hours=hour_offset) for hour_offset in range(mix_hours)]


def run_bronze() -> Dict[str, Any]:
    bronze_config = load_stage_config("bronze")
    data_dir = Path(bronze_config["data_dir"])
    zone = bronze_config["zone"]
    api_base_url = bronze_config["api_base_url"]
    mix_hours = bronze_config["mix_hours"]
    datetime_str = bronze_config["datetime"]
    ingestion_time = datetime.datetime.now(datetime.timezone.utc)

    flows = fetch_electricity_flows_history(zone, api_base_url)
    flow_path = save_bronze_record(
        data_dir,
        "flows",
        zone,
        flows["payload"],
        flows["request"],
        ingestion_time,
        record_id="history",
    )

    mix_paths = []
    for mix_dt in build_mix_datetimes(datetime_str, mix_hours):
        mix_query = mix_dt.strftime("%Y-%m-%d %H:%M")
        mix = fetch_electricity_mix_past(zone, mix_query, api_base_url)
        mix_path = save_bronze_record(
            data_dir,
            "mix",
            zone,
            mix["payload"],
            mix["request"],
            ingestion_time,
            record_id=mix_query,
        )
        mix_paths.append(str(mix_path))

    metadata = {
        "stage": "bronze",
        "zone": zone,
        "datetime": datetime_str,
        "mix_hours": mix_hours,
        "ingestion_time": ingestion_time.isoformat(),
        "flow_record": str(flow_path),
        "mix_records": mix_paths,
    }
    save_run_metadata(data_dir, metadata)
    return metadata


def run_silver() -> Dict[str, Any]:
    silver_config = load_stage_config("silver")
    bronze_dir = Path(silver_config["bronze_dir"])
    silver_dir = Path(silver_config["silver_dir"])
    silver_dir.mkdir(parents=True, exist_ok=True)

    flows = build_silver_flows(bronze_dir, silver_dir)
    mix = build_silver_mix(bronze_dir, silver_dir)

    metadata = {
        "stage": "silver",
        "bronze_dir": str(bronze_dir),
        "silver_dir": str(silver_dir),
        "flow_rows": len(flows),
        "mix_rows": len(mix),
    }
    save_run_metadata(silver_dir, metadata)
    return metadata


def run_gold() -> Dict[str, Any]:
    gold_config = load_stage_config("gold")
    silver_dir = Path(gold_config["silver_dir"])
    gold_dir = Path(gold_config["gold_dir"])
    gold_dir.mkdir(parents=True, exist_ok=True)

    silver_flows = load_silver_table(silver_dir / "flows" / "parquet")
    silver_mix = load_silver_table(silver_dir / "mix" / "parquet")
    daily_mix = build_gold_daily_mix(silver_mix, gold_dir)
    net_flows = build_gold_net_import_export(silver_flows, gold_dir)

    metadata = {
        "stage": "gold",
        "silver_dir": str(silver_dir),
        "gold_dir": str(gold_dir),
        "daily_mix_rows": len(daily_mix),
        "imports_rows": len(net_flows["imports"]),
        "exports_rows": len(net_flows["exports"]),
    }
    save_run_metadata(gold_dir, metadata)
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Run structured Electricity Maps ETL stages.")
    parser.add_argument(
        "--stage",
        choices=["bronze", "silver", "gold", "all"],
        default="all",
        help="Which stage to run",
    )
    args = parser.parse_args()
    stage = args.stage
    if stage == "bronze":
        result = run_bronze()
    elif stage == "silver":
        result = run_silver()
    elif stage == "gold":
        result = run_gold()
    else:
        result = {
            "bronze": run_bronze(),
            "silver": run_silver(),
            "gold": run_gold(),
        }
    print(json.dumps(result, indent=2))
