import datetime
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

from .config import load_credentials


def build_source_url(url: str, params: Optional[Dict[str, Any]] = None) -> str:
    request = requests.Request("GET", url, params=params)
    prepared = request.prepare()
    return prepared.url


def get_auth_token() -> str:
    credentials = load_credentials()
    api_key = credentials.get("api_key")
    if not api_key:
        raise ValueError("Missing api_key in config/credentials.json")
    return api_key


def send_api_request(url: str, headers: Dict[str, str], params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    response = requests.get(url, headers=headers, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def fetch_electricity_flows_history(zone: str, api_base_url: str) -> Dict[str, Any]:
    url = f"{api_base_url}/v3/electricity-flows/history"
    params = {"zone": zone}
    headers = {"auth-token": get_auth_token()}
    return {
        "request": {
            "url": build_source_url(url, params),
            "method": "GET",
            "params": params,
            "headers": headers,
        },
        "payload": send_api_request(url, headers, params),
    }


def fetch_electricity_mix_past(zone: str, datetime_str: str, api_base_url: str) -> Dict[str, Any]:
    url = f"{api_base_url}/v4/electricity-mix/past"
    params = {"zone": zone, "datetime": datetime_str}
    headers = {"auth-token": get_auth_token()}
    return {
        "request": {
            "url": build_source_url(url, params),
            "method": "GET",
            "params": params,
            "headers": headers,
        },
        "payload": send_api_request(url, headers, params),
    }


def save_bronze_record(
    base_dir: Path,
    stream_name: str,
    zone: str,
    payload: Dict[str, Any],
    request_metadata: Dict[str, Any],
    ingestion_time: datetime.datetime,
    record_id: Optional[str] = None,
) -> Path:
    partition_dir = (
        base_dir
        / "bronze"
        / stream_name
        / f"year={ingestion_time.year:04d}"
        / f"month={ingestion_time.month:02d}"
        / f"day={ingestion_time.day:02d}"
    )
    partition_dir.mkdir(parents=True, exist_ok=True)
    suffix = f"_{record_id}" if record_id else ""
    sanitized = suffix.replace(" ", "_").replace(":", "-")
    file_path = partition_dir / f"{stream_name}_{ingestion_time.strftime('%Y%m%dT%H%M%SZ')}{sanitized}.json"
    record = {
        "ingested_at": ingestion_time.isoformat(),
        "stream": stream_name,
        "zone": zone,
        "request": request_metadata,
        "data": payload,
    }
    file_path.write_text(json.dumps(record, indent=2))
    return file_path


def list_bronze_files(base_dir: Path, stream_name: str) -> List[Path]:
    root = base_dir / "bronze" / stream_name
    return sorted(root.rglob("*.json")) if root.exists() else []
