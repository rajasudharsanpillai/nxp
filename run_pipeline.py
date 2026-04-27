import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from electricity_maps_etl.pipeline import main

if __name__ == "__main__":
    main()
