import sys
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
from electricity_maps_etl.pipeline import build_mix_datetimes
from electricity_maps_etl.silver import flows_history_to_dataframe, mix_past_to_dataframe, write_parquet_and_delta


class TestPipeline(unittest.TestCase):
    def test_flows_history_to_dataframe(self):
        raw = [
            {
                "zone": "FR",
                "ingested_at": "2026-04-27T12:00:00+00:00",
                "source_url": "https://example.com",
                "data": {
                    "history": [
                        {
                            "datetime": "2026-04-26T16:00:00.000Z",
                            "import": {"BE": 100.0},
                            "export": {"CH": 50.0},
                        }
                    ]
                },
            }
        ]
        df = flows_history_to_dataframe(raw)
        self.assertEqual(len(df), 2)
        self.assertSetEqual(set(df["direction"]), {"import", "export"})
        self.assertEqual(set(df["counterparty_zone"]), {"BE", "CH"})
        self.assertTrue("date" in df.columns)

    def test_mix_past_to_dataframe(self):
        raw = [
            {
                "zone": "FR",
                "ingested_at": "2026-04-27T12:00:00+00:00",
                "source_url": "https://example.com",
                "data": {
                    "data": [
                        {
                            "datetime": "2026-04-25T16:00:00.000Z",
                            "mix": {"nuclear": 42000.0, "wind": 1000.0},
                            "isEstimated": True,
                            "estimationMethod": "SANDBOX_MODE_DATA",
                        }
                    ]
                },
            }
        ]
        df = mix_past_to_dataframe(raw)
        self.assertEqual(len(df), 2)
        self.assertEqual(set(df["fuel"]), {"nuclear", "wind"})
        self.assertTrue("date" in df.columns)

    def test_write_parquet_and_delta_creates_directories(self):
        df = pd.DataFrame([{"date": "2026-04-25", "year": 2026, "month": 4, "day": 25, "value": 1.0}])
        with tempfile.TemporaryDirectory() as temp_dir:
            parquet_dir = Path(temp_dir) / "parquet"
            delta_dir = Path(temp_dir) / "delta"
            write_parquet_and_delta(df, parquet_dir, delta_dir, partition_by=["year", "month", "day"])
            self.assertTrue(parquet_dir.exists())
            self.assertTrue(delta_dir.exists())
            self.assertTrue((delta_dir / "_delta_log").exists())

    def test_build_mix_datetimes_default(self):
        datetimes = build_mix_datetimes(None, 2)
        self.assertEqual(len(datetimes), 2)


if __name__ == "__main__":
    unittest.main()
