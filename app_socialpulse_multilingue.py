import json
from pathlib import Path
from collections import Counter

import pandas as pd
import streamlit as st
import plotly.express as px
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.cluster import KMeans

BASE_DIR = Path(__file__).resolve().parent
FICHIERS = {
    "Français": BASE_DIR / "data" / "train.jsonl",
    "Anglais": BASE_DIR / "data" / "train_en.jsonl",
    "Arabe": BASE_DIR / "data" / "train_ar.jsonl",
}
SENTIMENTS = {0: "Négatif", 1: "Neutre", 2: "Positif"}
COULEURS = {"Négatif": "#e74c3c", "Neutre": "#95a5a6", "Positif": "#2ecc71"}

STOPWORDS_FR = {
    "le", "la", "les", "un", "une", "des", "de", "du", "et", "ou", "en", "dans",
    "pour", "par", "sur", "avec", "ce", "ça", "cette", "ces", "je", "tu", "il",
    "elle", "nous", "vous", "ils", "elles", "est", "sont", "être", "avoir",
    "que", "qui", "quoi", "mais", "pas", "plus", "très", "au", "aux", "mon",
    "ma", "mes", "ton", "ta", "son", "sa", "on", "y", "se", "ne", "si", "comme",
}
STOPWORDS_AR = {
    "في", "من", "على", "إلى", "الى", "عن", "مع", "هذا", "هذه", "ذلك", "التي",
    "الذي", "هو", "هي", "أنا", "نحن", "هم", "كان", "كانت", "ما", "لا", "لم",
    "لن", "كل", "قد", "بعد", "قبل", "بين", "عند", "هناك", "هنا", "إن", "أن",
}

st.set_page_config(page_title="SocialPulse", page_icon="📊", layout="wide")


@st.cache_data
def charger_donnees():
    frames = []
    for langue, chemin in FICHIERS.items():
        if not chemin.exists():
            continue
        lignes = []
        with chemin.open("r", encoding="utf-8") as fichier:
            for ligne in fichier:
                ligne = ligne.strip()
                if not ligne:
                    continue
                try:
                    lignes.append(json.loads(ligne))
                except json.JSONDecodeError:
                    continue
        if lignes:
            df = pd.DataFrame(lignes)
            if "text" not in df.columns or "label" not in df.columns:
                continue
            df = df[["text", "label"]].copy()
            df["langue"] = langue
            df["text"] = df["text"].fillna("").astype(str)
            df["label"] = pd.to_numeric(df["label"], errors="coerce")
            df = df.dropna(subset=["label"])
            df["label"] = df["label"].astype(int)
            df = df[df["label"].isin(SENTIMENTS)]
            frames.append(df)
    if not frames:
        return pd.DataFrame(columns=["text", "label", "langue", "sentiment"])
    resultat = pd.concat(frames, ignore_index=True)
    resultat["sentiment"] = resultat["label"].map(SENTIMENTS)
    return resultat


df = charger_donnees()
st.title("📊 SocialPulse")
st.caption("Analyse multilingue des sentiments, thèmes et mots fréquents sur les réseaux sociaux.")

if df.empty:
    st.error("Aucune donnée n’a été chargée. Vérifie les fichiers dans le dossier data/.")
    st.stop()

with st.sidebar:
    st.header("Navigation")
    page = st.radio(
        "Choisir une page",
        ["Accueil", "Analyse des sentiments", "Détection des thèmes", "Tendances", "Publications"],
    )
    langues_disponibles = sorted(df["langue"].unique().tolist())
    langue_choisie = st.selectbox("Langue", ["Toutes"] + langues_disponibles)

df_filtre = df if langue_choisie == "Toutes" else df[df["langue"] == langue_choisie]
df_filtre = df_filtre.copy()

if page == "Accueil":
    st.subheader("Vue d’ensemble")
    c1, c2, c3 = st.columns(3)
    c1.metric("Publications analysées", f"{len(df):,}".replace(",", " "))
    c2.metric("Langues disponibles", df["langue"].nunique())
    c3.metric("Textes vides", int((df["text"].str.strip() == "").sum()))

    par_langue = df.groupby("langue").size().reset_index(name="Publications")
    fig = px.bar(par_langue, x="langue", y="Publications", color="langue",
                 title="Répartition des publications par langue")
    st.plotly_chart(fig, use_container_width=True)

    repartition = df.groupby(["langue", "sentiment"]).size().reset_index(name="Nombre")
    fig2 = px.bar(repartition, x="langue", y="Nombre", color="sentiment",
                  barmode="group", color_discrete_map=COULEURS,
                  title="Sentiments par langue")
    st.plotly_chart(fig2, use_container_width=True)
    st.info("Les fichiers ne contiennent pas de dates : la page Tendances présente donc les mots fréquents, pas une évolution chronologique.")

elif page == "Analyse des sentiments":
    st.subheader("Analyse des sentiments")
    if df_filtre.empty:
        st.warning("Aucune publication pour ce filtre.")
    else:
        repartition = df_filtre["sentiment"].value_counts().rename_axis("Sentiment").reset_index(name="Nombre")
        fig = px.pie(repartition, names="Sentiment", values="Nombre",
                     color="Sentiment", color_discrete_map=COULEURS,
                     title="Répartition des sentiments")
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(repartition, use_container_width=True, hide_index=True)
        st.markdown("**Exemples de publications**")
        for sentiment in ["Négatif", "Neutre", "Positif"]:
            exemples = df_filtre[df_filtre["sentiment"] == sentiment].head(3)
            if not exemples.empty:
                st.markdown(f"**{sentiment}**")
                for texte in exemples["text"]:
                    st.write("•", texte)

elif page == "Détection des thèmes":
    st.subheader("Détection de thèmes par regroupement automatique")
    st.caption("TF-IDF transforme les textes en vecteurs numériques ; K-means regroupe ensuite les textes similaires.")
    textes = df_filtre.loc[df_filtre["text"].str.strip() != "", "text"].tolist()
    if len(textes) < 3:
        st.warning("Il faut au moins trois textes non vides pour détecter des thèmes.")
    else:
        nombre_max = min(8, len(textes))
        k = st.slider("Nombre de thèmes (clusters)", min_value=2, max_value=nombre_max, value=min(4, nombre_max))
        try:
            vectoriseur = TfidfVectorizer(max_features=3000, max_df=0.95, min_df=2)
            matrice = vectoriseur.fit_transform(textes)
            modele = KMeans(n_clusters=k, random_state=42, n_init=10)
            groupes = modele.fit_predict(matrice)
            termes = vectoriseur.get_feature_names_out()
            st.markdown("**Mots représentatifs de chaque thème**")
            for i, centre in enumerate(modele.cluster_centers_):
                top_indices = centre.argsort()[-8:][::-1]
                mots = [termes[j] for j in top_indices]
                st.write(f"**Thème {i + 1} :** " + ", ".join(mots))
            resultats = pd.DataFrame({"Publication": textes, "Thème": [f"Thème {x + 1}" for x in groupes]})
            st.dataframe(resultats.head(100), use_container_width=True, hide_index=True)
            st.caption("Conseil : analyse les thèmes séparément par langue, car les mots de langues différentes ne sont pas directement comparables.")
        except ValueError as erreur:
            st.error(f"Impossible de créer les thèmes avec ces textes : {erreur}. Essaie un autre filtre ou vérifie les données.")

elif page == "Tendances":
    st.subheader("Mots fréquents")
    st.caption("Les données ne comportent pas de date ; ce graphique montre la fréquence des mots, pas leur évolution dans le temps.")
    if df_filtre.empty:
        st.warning("Aucune publication pour ce filtre.")
    else:
        stopwords = set(ENGLISH_STOP_WORDS)
        if langue_choisie == "Français":
            stopwords = STOPWORDS_FR
        elif langue_choisie == "Arabe":
            stopwords = STOPWORDS_AR
        elif langue_choisie == "Toutes":
            stopwords = set(ENGLISH_STOP_WORDS) | STOPWORDS_FR | STOPWORDS_AR

        mots = []
        for texte in df_filtre["text"].astype(str):
            for mot in texte.lower().split():
                mot = "".join(c for c in mot if c.isalnum() or c in ("'", "’"))
                if len(mot) > 2 and mot not in stopwords and not mot.startswith(("http", "@")):
                    mots.append(mot)
        frequences = Counter(mots).most_common(20)
        if frequences:
            freq_df = pd.DataFrame(frequences, columns=["Mot", "Fréquence"])
            fig = px.bar(freq_df.sort_values("Fréquence"), x="Fréquence", y="Mot",
                         orientation="h", title="Top 20 des mots les plus fréquents")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.warning("Aucun mot exploitable trouvé.")

elif page == "Publications":
    st.subheader("Explorer les publications")
    col1, col2 = st.columns(2)
    with col1:
        sentiment_choisi = st.selectbox("Filtrer par sentiment", ["Tous", "Négatif", "Neutre", "Positif"])
    with col2:
        recherche = st.text_input("Rechercher un mot ou une expression")
    affichage = df_filtre.copy()
    if sentiment_choisi != "Tous":
        affichage = affichage[affichage["sentiment"] == sentiment_choisi]
    if recherche.strip():
        affichage = affichage[affichage["text"].str.contains(recherche.strip(), case=False, na=False, regex=False)]
    st.write(f"**{len(affichage):,} publication(s)**".replace(",", " "))
    st.dataframe(affichage[["langue", "sentiment", "text"]], use_container_width=True, hide_index=True)
