"""SocialPulse : visualisation du pipeline, des sentiments et des thèmes."""

from __future__ import annotations

import json

import joblib
import pandas as pd
import plotly.express as px
import streamlit as st

from socialpulse_commun import LABELS, MODELES, NOMS_LANGUES
import stockage

COULEURS = {"Négatif": "#e74c3c", "Neutre": "#95a5a6", "Positif": "#2ecc71"}
ORDRE_LANGUES = ["Français", "Anglais", "Arabe"]

st.set_page_config(page_title="SocialPulse", page_icon="📊", layout="wide")


def lire_json_local(chemin):
    if not chemin.exists():
        return None
    return json.loads(chemin.read_text(encoding="utf-8"))


@st.cache_data
def charger_silver():
    return stockage.lire_parquet(stockage.SILVER)


@st.cache_data
def charger_comptages():
    table = stockage.lire_parquet_dossier(stockage.COMPTAGES)
    table["label"] = table["label"].astype(int)
    table["langue_nom"] = table["langue"].map(NOMS_LANGUES)
    table["sentiment"] = table["label"].map(LABELS)
    return table


@st.cache_data
def charger_mots():
    table = stockage.lire_parquet_dossier(stockage.MOTS)
    table["langue_nom"] = table["langue"].map(NOMS_LANGUES)
    return table


@st.cache_data
def charger_clusters():
    table = stockage.lire_parquet(stockage.CLUSTERS)
    table["langue_nom"] = table["langue"].map(NOMS_LANGUES)
    table["Thème"] = table["theme"].map(lambda numero: f"Thème {numero}")
    return table


@st.cache_resource
def charger_modele(code):
    return joblib.load(MODELES / f"sentiment_{code}.joblib")


def fichiers_prets():
    return all(
        [
            stockage.existe(stockage.SILVER),
            stockage.existe_prefixe(stockage.COMPTAGES),
            stockage.existe_prefixe(stockage.MOTS),
            stockage.existe(stockage.CLUSTERS),
            stockage.existe(stockage.THEMES),
            (MODELES / "metriques.json").exists(),
        ]
    )


st.title("📊 SocialPulse")
st.caption(
    "Sentiment et thèmes sur des publications de réseaux sociaux en français, anglais et arabe."
)

try:
    stockage.assurer_bucket()
except SystemExit as exc:
    st.error(str(exc))
    st.stop()

if not fichiers_prets():
    st.error(
        "Les résultats du pipeline ne sont pas encore dans le bucket MinIO. "
        "Dans le dossier du projet, lancez : python executer_pipeline.py"
    )
    st.stop()

silver = charger_silver()
comptages = charger_comptages()
mots = charger_mots()
clusters = charger_clusters()
themes = {bloc["langue"]: bloc for bloc in (stockage.lire_json(stockage.THEMES) or [])}
metriques = lire_json_local(MODELES / "metriques.json")
ingestion = stockage.lire_json(stockage.INGESTION) or {}
spark_stats = stockage.lire_json(stockage.SPARK_STATS) or {}

with st.sidebar:
    st.header("Navigation")
    page = st.radio(
        "Choisir une page",
        [
            "Accueil",
            "Analyse des sentiments",
            "Détection des thèmes",
            "Tendances",
            "Publications",
            "Pipeline",
        ],
    )
    langue_nom = st.selectbox("Langue", ["Toutes"] + ORDRE_LANGUES)

code_langue = {nom: code for code, nom in NOMS_LANGUES.items()}.get(langue_nom)


def filtrer_langue(table, colonne="langue_nom"):
    if langue_nom == "Toutes":
        return table
    return table[table[colonne] == langue_nom]


if page == "Accueil":
    st.subheader("Vue d’ensemble")
    c1, c2, c3 = st.columns(3)
    c1.metric("Publications nettoyées", f"{len(silver):,}".replace(",", " "))
    c2.metric("Langues", silver["langue"].nunique())
    c3.metric("Textes vides retirés", ingestion.get("textes_vides_retires", 0))

    st.markdown(
        "Les comptages ci-dessous viennent du job Spark. "
        "Les labels sont ceux du corpus annoté Cardiff NLP."
    )
    vue = filtrer_langue(comptages)
    fig = px.bar(
        vue,
        x="langue_nom",
        y="nombre",
        color="sentiment",
        barmode="group",
        color_discrete_map=COULEURS,
        title="Sentiments par langue (Spark)",
        category_orders={"langue_nom": ORDRE_LANGUES, "sentiment": list(COULEURS)},
    )
    st.plotly_chart(fig, width="stretch")

    lignes = []
    for code, bloc in metriques.items():
        lignes.append(
            {
                "Langue": NOMS_LANGUES[code],
                "Accuracy test": bloc["test"]["accuracy"],
                "Macro-F1 test": bloc["test"]["macro_f1"],
            }
        )
    st.markdown("**Modèles de sentiment sur le jeu de test**")
    st.dataframe(pd.DataFrame(lignes), width="stretch", hide_index=True)

elif page == "Analyse des sentiments":
    st.subheader("Analyse des sentiments")
    vue = filtrer_langue(comptages)
    if vue.empty:
        st.warning("Aucun comptage pour ce filtre.")
    else:
        fig = px.bar(
            vue,
            x="sentiment",
            y="nombre",
            color="sentiment",
            color_discrete_map=COULEURS,
            facet_col="langue_nom" if langue_nom == "Toutes" else None,
            title="Répartition issue du job Spark",
            category_orders={"sentiment": list(COULEURS)},
        )
        st.plotly_chart(fig, width="stretch")

    codes = list(NOMS_LANGUES) if langue_nom == "Toutes" else [code_langue]
    for code in codes:
        bloc = metriques[code]
        st.markdown(f"**{NOMS_LANGUES[code]} — test**")
        m1, m2, m3 = st.columns(3)
        m1.metric("Textes de test", bloc["n_test"])
        m2.metric("Accuracy", bloc["test"]["accuracy"])
        m3.metric("Macro-F1", bloc["test"]["macro_f1"])
        lignes = []
        for nom, scores in bloc["test"]["par_classe"].items():
            lignes.append(
                {
                    "Classe": nom,
                    "Précision": round(scores["precision"], 3),
                    "Rappel": round(scores["recall"], 3),
                    "F1": round(scores["f1-score"], 3),
                    "Effectif": int(scores["support"]),
                }
            )
        st.dataframe(pd.DataFrame(lignes), width="stretch", hide_index=True)

    st.markdown("**Essayer une publication**")
    if langue_nom == "Toutes":
        st.info("Choisissez une langue dans le menu pour classer un texte.")
    else:
        with st.form("classer_texte"):
            texte = st.text_area("Texte à classer", height=120)
            soumis = st.form_submit_button("Classer")
        if soumis and texte.strip():
            modele = charger_modele(code_langue)
            prediction = int(modele.predict([texte.strip()])[0])
            st.success(f"Sentiment prédit : {LABELS[prediction]}")

elif page == "Détection des thèmes":
    st.subheader("Thèmes par regroupement, langue par langue")
    st.caption(
        "TF-IDF, puis K-means (4 groupes) sur le jeu d’entraînement. "
        "L’ACP projette les mêmes textes sur deux axes pour le graphique."
    )
    if langue_nom == "Toutes":
        st.info("Chaque ACP est calculée dans une seule langue. Choisissez-en une pour le graphique.")
        for code in NOMS_LANGUES:
            bloc = themes[code]
            st.markdown(
                f"**{NOMS_LANGUES[code]}** — variance expliquée par les deux axes : "
                f"{bloc['variance_expliquee_totale']:.1%}"
            )
            for theme in bloc["themes"]:
                st.write(
                    f"Thème {theme['theme']} ({theme['taille']} textes) : "
                    + ", ".join(theme["mots"])
                )
    else:
        bloc = themes[code_langue]
        st.write(
            f"Variance expliquée par les deux axes : {bloc['variance_expliquee_totale']:.1%} "
            f"({bloc['variance_expliquee'][0]:.1%} et {bloc['variance_expliquee'][1]:.1%})."
        )
        for theme in bloc["themes"]:
            st.write(
                f"**Thème {theme['theme']}** ({theme['taille']} textes) : "
                + ", ".join(theme["mots"])
            )
        vue = clusters[clusters["langue"] == code_langue]
        fig = px.scatter(
            vue,
            x="acp_x",
            y="acp_y",
            color="Thème",
            hover_data={"text": True, "sentiment": True, "acp_x": False, "acp_y": False},
            title=f"Projection ACP — {langue_nom}",
        )
        st.plotly_chart(fig, width="stretch")

elif page == "Tendances":
    st.subheader("Mots fréquents")
    st.caption("Top 30 calculé dans Spark par reduceByKey, après retrait des mots outils.")
    vue = filtrer_langue(mots)
    if langue_nom == "Toutes":
        extraits = [partie.nlargest(12, "nombre") for _, partie in vue.groupby("langue_nom")]
        vue = pd.concat(extraits, ignore_index=True)
        fig = px.bar(
            vue,
            x="nombre",
            y="mot",
            color="langue_nom",
            facet_col="langue_nom",
            orientation="h",
            title="Mots les plus fréquents",
            category_orders={"langue_nom": ORDRE_LANGUES},
        )
        fig.update_yaxes(matches=None, showticklabels=True)
    else:
        fig = px.bar(
            vue.sort_values("nombre"),
            x="nombre",
            y="mot",
            orientation="h",
            title=f"Top 30 — {langue_nom}",
        )
    fig.update_layout(height=720)
    st.plotly_chart(fig, width="stretch")

elif page == "Publications":
    st.subheader("Explorer les publications")
    affichage = silver.copy()
    affichage["langue_nom"] = affichage["langue"].map(NOMS_LANGUES)
    affichage["sentiment"] = affichage["label"].map(LABELS)
    if langue_nom != "Toutes":
        affichage = affichage[affichage["langue_nom"] == langue_nom]
    col1, col2 = st.columns(2)
    with col1:
        sentiment_choisi = st.selectbox(
            "Filtrer par sentiment",
            ["Tous", "Négatif", "Neutre", "Positif"],
        )
    with col2:
        recherche = st.text_input("Rechercher un mot ou une expression")
    if sentiment_choisi != "Tous":
        affichage = affichage[affichage["sentiment"] == sentiment_choisi]
    if recherche.strip():
        affichage = affichage[
            affichage["text"].str.contains(recherche.strip(), case=False, na=False, regex=False)
        ]
    st.write(f"**{len(affichage):,} publication(s)**".replace(",", " "))
    st.dataframe(
        affichage[["langue_nom", "split", "sentiment", "text"]],
        width="stretch",
        hide_index=True,
    )

elif page == "Pipeline":
    st.subheader("Chemin des données")
    st.markdown(
        """
| Étape | Outil | Ce qui est produit |
| --- | --- | --- |
| Source | Dataset Cardiff NLP, fichiers JSONL | Train, validation et test en français, anglais et arabe |
| Ingestion | Batch Python | `s3a://socialpulse/bronze/tweets.parquet` |
| Nettoyage | Pandas | `s3a://socialpulse/silver/tweets.parquet` |
| Stockage | MinIO, API S3 | Bucket `socialpulse`, préfixes bronze, silver, gold |
| Traitement | Spark `local[*]`, groupBy et reduceByKey | Comptages de sentiments et mots fréquents |
| Réduction | ACP (PCA) et K-means, une langue à la fois | `s3a://socialpulse/gold/clusters.parquet` |
| Fouille | TF-IDF et régression logistique | Trois modèles dans `modeles/` |
| Visualisation | Streamlit et Plotly | Cet écran |
        """
    )
    c1, c2, c3 = st.columns(3)
    c1.metric("Lignes silver", ingestion.get("silver", len(silver)))
    c2.metric("Lignes lues par Spark", spark_stats.get("lignes_lues", "—"))
    c3.metric("Textes projetés (train)", f"{len(clusters):,}".replace(",", " "))
    st.write("Master Spark :", spark_stats.get("master", "local[*]"))
    st.write("Bucket :", f"`{stockage.BUCKET}` sur {stockage.ENDPOINT}")
    st.markdown(
        f"Console MinIO : [{stockage.CONSOLE}]({stockage.CONSOLE}) "
        f"(utilisateur `{stockage.ACCESS_KEY}`, mot de passe `{stockage.SECRET_KEY}`)."
    )
    st.write(
        "L’ingestion est en batch parce que la source est un corpus figé, pas un flux en direct. "
        "Le lac est le bucket MinIO : bronze, silver et gold. Spark lit et écrit "
        "`s3a://socialpulse/...`. Le calcul reste en local. La même adresse S3 "
        "viserait un bucket cloud en changeant uniquement l’endpoint."
    )
