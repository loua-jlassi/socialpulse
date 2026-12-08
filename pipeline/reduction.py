"""Réduction par langue : ACP (PCA) pour la projection, K-means pour les thèmes."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.feature_extraction.text import TfidfVectorizer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from socialpulse_commun import LABELS, LANGUES, STOPWORDS
import stockage

K = 4
MAX_FEATURES = 3000


def reduire_langue(textes: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    langue = textes["langue"].iloc[0]
    corpus = textes["text"].tolist()
    vectoriseur = TfidfVectorizer(
        max_features=MAX_FEATURES,
        max_df=0.95,
        min_df=2,
        stop_words=sorted(STOPWORDS[langue]),
    )
    matrice = vectoriseur.fit_transform(corpus)
    dense = matrice.toarray()

    acp = PCA(n_components=2, random_state=42)
    coords = acp.fit_transform(dense)

    kmeans = KMeans(n_clusters=K, random_state=42, n_init=10)
    groupes = kmeans.fit_predict(matrice)

    termes = vectoriseur.get_feature_names_out()
    themes = []
    for indice, centre in enumerate(kmeans.cluster_centers_):
        top = centre.argsort()[-8:][::-1]
        themes.append(
            {
                "theme": int(indice + 1),
                "taille": int((groupes == indice).sum()),
                "mots": [termes[j] for j in top],
            }
        )

    resultat = textes[["text", "label", "langue", "split"]].copy()
    resultat["sentiment"] = resultat["label"].map(LABELS)
    resultat["theme"] = [int(g + 1) for g in groupes]
    resultat["acp_x"] = coords[:, 0]
    resultat["acp_y"] = coords[:, 1]

    resume = {
        "langue": langue,
        "n": int(len(resultat)),
        "k": K,
        "variance_expliquee": [round(float(v), 4) for v in acp.explained_variance_ratio_],
        "variance_expliquee_totale": round(float(acp.explained_variance_ratio_.sum()), 4),
        "themes": themes,
    }
    return resultat, resume


def main() -> None:
    if not stockage.existe(stockage.SILVER):
        raise SystemExit("Silver introuvable dans MinIO. Lancez d'abord pipeline/ingestion.py.")
    silver = stockage.lire_parquet(stockage.SILVER)
    train = silver[silver["split"] == "train"].copy()
    if train.empty:
        raise SystemExit("Aucun texte d'entraînement dans le silver.")

    tables = []
    resumes = []
    for langue in LANGUES:
        partie = train[train["langue"] == langue]
        if len(partie) < K:
            raise SystemExit(f"Pas assez de textes pour {langue}.")
        table, resume = reduire_langue(partie)
        tables.append(table)
        resumes.append(resume)
        print(
            langue,
            "n=",
            resume["n"],
            "variance ACP",
            resume["variance_expliquee_totale"],
        )

    clusters = pd.concat(tables, ignore_index=True)
    stockage.ecrire_parquet(clusters, stockage.CLUSTERS)
    stockage.ecrire_json(resumes, stockage.THEMES)
    print(f"Clusters : {stockage.uri(stockage.CLUSTERS)} ({len(clusters)} lignes)")


if __name__ == "__main__":
    main()
