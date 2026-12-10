"""Public-host entrypoint: use the validated read-only snapshot, no DB credentials."""

import os
import runpy
from pathlib import Path

os.environ["DATA_SOURCE"] = "snapshot"
runpy.run_path(str(Path(__file__).resolve().with_name("app.py")), run_name="__main__")
