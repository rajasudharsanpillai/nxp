import argparse
import datetime
import json
import os
from typing import Any, Dict, Optional

import requests

BASE_URL = "https://api.electricitymaps.com"
DEFAULT_ZONE = "FR"
DEFAULT_DATETIME = "2026-04-25 16:39"


def get_auth_token(provided_token: Optional[str] = None) -> str:
    token = provided_token or os.environ.get("ELECTRICITYMAPS_AUTH_TOKEN")
    if not token:
        raise ValueError(
            "Missing auth token for Electricity Maps API. Set ELECTRICITYMAPS_AUTH_TOKEN or pass --token."
        )
    return token


def get_headers(auth_token: Optional[str] = None) -> Dict[str, str]:
    return {"auth-token": get_auth_token(auth_token)}


def fetch_electricity_flows_history(zone: str = DEFAULT_ZONE, auth_token: Optional[str] = None) -> Dict[str, Any]:
    """Fetch historical electricity flow data for a given zone."""
    url = f"{BASE_URL}/v3/electricity-flows/history"
    headers = get_headers(auth_token)
    params = {"zone": zone}
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()


def fetch_electricity_mix_past(
    zone: str = DEFAULT_ZONE,
    datetime_str: Optional[str] = None,
    auth_token: Optional[str] = None,
) -> Dict[str, Any]:
    """Fetch past electricity mix data for a given zone and datetime."""
    url = f"{BASE_URL}/v4/electricity-mix/past"
    headers = get_headers(auth_token)
    if datetime_str is None:
        datetime_str = datetime.datetime.utcnow().strftime("%Y-%m-%d %H:%M")
    params = {"zone": zone, "datetime": datetime_str}
    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch Electricity Maps history and mix data.")
    parser.add_argument("--zone", default=DEFAULT_ZONE, help="Zone code to request, e.g. FR")
    parser.add_argument("--token", help="Electricity Maps API auth token")
    parser.add_argument(
        "--datetime",
        help="Datetime for the electricity mix past request, e.g. '2026-04-25 16:39'",
        default=DEFAULT_DATETIME,
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    try:
        flows_history = fetch_electricity_flows_history(zone=args.zone, auth_token=args.token)
        mix_past = fetch_electricity_mix_past(zone=args.zone, datetime_str=args.datetime, auth_token=args.token)

        print("=== Electricity Flows History ===")
        print(json.dumps(flows_history, indent=2))
        print("\n=== Electricity Mix Past ===")
        print(json.dumps(mix_past, indent=2))
    except requests.HTTPError as exc:
        print(f"Failed to fetch electricity data: {exc}")
    except Exception as exc:
        print(f"Failed to fetch electricity data: {exc}")


if __name__ == "__main__":
    main()
