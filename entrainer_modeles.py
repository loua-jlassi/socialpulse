"""Entraîne un classifieur de sentiment par langue et enregistre le modèle."""

from __future__ import annotations

import json

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.pipeline import Pipeline

from socialpulse_commun import LABELS, LANGUES, MODELES
import stockage


def partie(table: pd.DataFrame, langue: str, split: str) -> pd.DataFrame:
    extrait = table[(table["langue"] == langue) & (table["split"] == split)].copy()
    if extrait.empty:
        raise ValueError(f"Aucune ligne {langue}/{split} dans le silver.")
    extrait["text"] = extrait["text"].fillna("").astype(str)
    extrait["label"] = extrait["label"].astype(int)
    return extrait


def vers_float(valeur):
    if isinstance(valeur, dict):
        return {cle: vers_float(item) for cle, item in valeur.items()}
    if isinstance(valeur, (int, float)):
        return float(valeur)
    return valeur


def main() -> None:
    if not stockage.existe(stockage.SILVER):
        raise SystemExit("Silver introuvable dans MinIO. Lancez d'abord pipeline/ingestion.py.")

    MODELES.mkdir(parents=True, exist_ok=True)
    metriques = {}
    silver = stockage.lire_parquet(stockage.SILVER)

    for langue in LANGUES:
        print("\n" + "=" * 55)
        print(f"ENTRAÎNEMENT : {langue.upper()}")
        print("=" * 55)

        train = partie(silver, langue, "train")
        validation = partie(silver, langue, "validation")
        test = partie(silver, langue, "test")

        modele = Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        max_features=10000,
                        ngram_range=(1, 2),
                        sublinear_tf=True,
                    ),
                ),
                (
                    "classification",
                    LogisticRegression(max_iter=2000, random_state=42),
                ),
            ]
        )
        modele.fit(train["text"], train["label"])

        pred_val = modele.predict(validation["text"])
        pred_test = modele.predict(test["text"])
        rapport = classification_report(
            test["label"],
            pred_test,
            labels=[0, 1, 2],
            target_names=[LABELS[0], LABELS[1], LABELS[2]],
            output_dict=True,
            zero_division=0,
        )

        accuracy_val = accuracy_score(validation["label"], pred_val)
        f1_val = f1_score(validation["label"], pred_val, average="macro")
        accuracy_test = accuracy_score(test["label"], pred_test)
        f1_test = f1_score(test["label"], pred_test, average="macro")

        print("Validation  accuracy", round(accuracy_val, 4), "macro-F1", round(f1_val, 4))
        print("Test        accuracy", round(accuracy_test, 4), "macro-F1", round(f1_test, 4))

        destination = MODELES / f"sentiment_{langue}.joblib"
        joblib.dump(modele, destination)
        print(f"Modèle enregistré : {destination}")

        metriques[langue] = {
            "n_train": int(len(train)),
            "n_validation": int(len(validation)),
            "n_test": int(len(test)),
            "validation": {
                "accuracy": round(float(accuracy_val), 4),
                "macro_f1": round(float(f1_val), 4),
            },
            "test": {
                "accuracy": round(float(accuracy_test), 4),
                "macro_f1": round(float(f1_test), 4),
                "par_classe": vers_float(
                    {
                        LABELS[0]: rapport[LABELS[0]],
                        LABELS[1]: rapport[LABELS[1]],
                        LABELS[2]: rapport[LABELS[2]],
                    }
                ),
            },
        }

    sortie = MODELES / "metriques.json"
    sortie.write_text(json.dumps(metriques, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nMétriques enregistrées : {sortie}")


if __name__ == "__main__":
    main()
