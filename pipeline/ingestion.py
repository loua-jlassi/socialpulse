"""Ingestion batch : JSONL officiels vers le bucket MinIO, bronze puis silver."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from socialpulse_commun import DATA_OFFICIAL, LANGUES, SPLITS, nettoyer_texte
import stockage


def lire_split(langue: str, split: str) -> pd.DataFrame:
    chemin = DATA_OFFICIAL / f"{split}_{langue}.jsonl"
    lignes = []
    with chemin.open(encoding="utf-8") as fichier:
        for ligne in fichier:
            ligne = ligne.strip()
            if not ligne:
                continue
            brut = json.loads(ligne)
            lignes.append(
                {
                    "text": brut.get("text"),
                    "label": brut.get("label"),
                    "langue": langue,
                    "split": split,
                }
            )
    return pd.DataFrame(lignes)


def main() -> None:
    stockage.assurer_bucket()
    bronze = pd.concat(
        [lire_split(langue, split) for langue in LANGUES for split in SPLITS],
        ignore_index=True,
    )
    bronze["label"] = pd.to_numeric(bronze["label"], errors="coerce")
    stockage.ecrire_parquet(bronze, stockage.BRONZE)

    silver = bronze.dropna(subset=["label"]).copy()
    silver["label"] = silver["label"].astype(int)
    silver["text"] = silver["text"].fillna("").map(nettoyer_texte)
    silver = silver[silver["text"] != ""].reset_index(drop=True)
    stockage.ecrire_parquet(silver, stockage.SILVER)

    stats = {
        "mode": "batch",
        "stockage": "MinIO",
        "endpoint": stockage.ENDPOINT,
        "console": stockage.CONSOLE,
        "bucket": stockage.BUCKET,
        "source": "data_official/*.jsonl",
        "bronze": int(len(bronze)),
        "silver": int(len(silver)),
        "bronze_uri": stockage.uri(stockage.BRONZE),
        "silver_uri": stockage.uri(stockage.SILVER),
        "textes_vides_retires": int(len(bronze) - len(silver)),
        "par_langue": {langue: int((silver["langue"] == langue).sum()) for langue in LANGUES},
        "par_split": {split: int((silver["split"] == split).sum()) for split in SPLITS},
    }
    stockage.ecrire_json(stats, stockage.INGESTION)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    print(f"Bronze : {stockage.uri(stockage.BRONZE)}")
    print(f"Silver : {stockage.uri(stockage.SILVER)}")


if __name__ == "__main__":
    main()
