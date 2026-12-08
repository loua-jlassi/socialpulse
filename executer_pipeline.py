"""Enchaîne entraînement, ingestion batch, Spark et réduction."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent
ETAPES = [
    "pipeline/ingestion.py",
    "entrainer_modeles.py",
    "pipeline/spark_traitement.py",
    "pipeline/reduction.py",
]


def main() -> None:
    for etape in ETAPES:
        print("\n" + "#" * 60, flush=True)
        print(etape, flush=True)
        print("#" * 60, flush=True)
        subprocess.run([sys.executable, str(RACINE / etape)], cwd=RACINE, check=True)
    print("\nPipeline terminé. Lancez : streamlit run app.py")


if __name__ == "__main__":
    main()
