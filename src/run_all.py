"""Run the complete project build in dependency order."""

import subprocess
import sys
from src.config import ROOT


def main():
    for module in ("src.pipeline", "src.analyze", "src.train_model"):
        print(f"\n=== Running {module} ===", flush=True)
        subprocess.run([sys.executable, "-m", module], cwd=ROOT, check=True)
    print(
        "\nBuild complete. Start the dashboard with: ./.venv/bin/python3 -m streamlit run app.py"
    )


if __name__ == "__main__":
    main()
