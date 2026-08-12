"""Run the full pipeline end to end: download -> build panel -> descriptives -> event study."""
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / "src"
STEPS = [
    "download_data.py",
    "01_build_panel.py",
    "02_descriptives.py",
    "03_event_study.py",
]

for step in STEPS:
    print(f"\n=== {step} ===")
    subprocess.run([sys.executable, str(SRC / step)], check=True)
