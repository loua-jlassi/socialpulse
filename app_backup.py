import streamlit as st
import pandas as pd
import plotly.express as px
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import KMeans

st.set_page_config(
    page_title="SocialPulse",
    page_icon="📊",
    layout="wide"
)

st.title("📊 SocialPulse")
st.subheader("Analyse des sentiments et détection des tendances")

@st.cache_data
def charger_donnees():
    df = pd.read_json("data/train.jsonl", lines=True)
    df["sentiment"] = df["label"].map({
        0: "Négatif",
        1: "Neutre",
        2: "Positif"
    })
    return df

df = charger_donnees()

col1, col2, col3 = st.columns(3)
col1.metric("Publications", len(df))
col2.metric("Négatives", int((df["label"] == 0).sum()))
col3.metric("Positives", int((df["label"] == 2).sum()))

st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Choisir une page",
    ["Accueil", "Analyse des sentiments", "Détection des thèmes", "Tendances", "Publications"]
)

if page == "Accueil":
    st.success("Dataset chargé avec succès !")
    st.write("Bienvenue sur SocialPulse.")
    st.write("Explore les sentiments exprimés dans les publications.")

elif page == "Analyse des sentiments":
    st.header("📈 Répartition des sentiments")
    repartition = (
        df["sentiment"].value_counts()
        .reindex(["Négatif", "Neutre", "Positif"], fill_value=0)
        .rename_axis("Sentiment")
        .reset_index(name="Nombre")
    )

    fig = px.bar(
        repartition,
        x="Sentiment",
        y="Nombre",
        color="Sentiment",
        text="Nombre",
        title="Nombre de publications par sentiment"
    )
    st.plotly_chart(fig, use_container_width=True)

    fig2 = px.pie(
        repartition,
        names="Sentiment",
        values="Nombre",
        title="Pourcentage des sentiments"
    )
    st.plotly_chart(fig2, use_container_width=True)


elif page == "Détection des thèmes":

    st.header("🔍 Détection automatique des thèmes")
    st.write(
        "TF-IDF transforme les textes en données numériques. "
        "K-Means regroupe ensuite les publications similaires."
    )

    nombre_themes = st.slider(
        "Nombre de thèmes",
        min_value=2,
        max_value=8,
        value=5
    )

    if st.button("Détecter les thèmes"):

        textes = df["text"].fillna("").astype(str)

        try:
            vectoriseur = TfidfVectorizer(
                max_features=2000,
                ngram_range=(1, 2),
                min_df=2,
                max_df=0.80,
                sublinear_tf=True
            )

            matrice = vectoriseur.fit_transform(textes)

            modele = KMeans(
                n_clusters=nombre_themes,
                random_state=42,
                n_init=20
            )

            groupes = modele.fit_predict(matrice)
            df_themes = df.copy()
            df_themes["Theme"] = groupes

            termes = vectoriseur.get_feature_names_out()

            repartition = (
                df_themes["Theme"]
                .value_counts()
                .sort_index()
                .rename_axis("Thème")
                .reset_index(name="Publications")
            )
            repartition["Thème"] += 1

            fig = px.bar(
                repartition,
                x="Thème",
                y="Publications",
                text="Publications",
                title="Répartition des publications par thème"
            )
            st.plotly_chart(fig, use_container_width=True)

            st.subheader("Mots-clés et exemples")

            for theme in range(nombre_themes):
                indices = modele.cluster_centers_[theme].argsort()[::-1][:10]
                mots = [termes[i] for i in indices]

                with st.expander(f"Thème {theme + 1}"):
                    st.write("**Mots-clés :**", ", ".join(mots))

                    exemples = df_themes[
                        df_themes["Theme"] == theme
                    ]["text"].head(5)

                    st.write("**Exemples de publications :**")
                    for texte in exemples:
                        st.write(f"• {texte}")

            st.caption(
                "Les thèmes sont des groupes de textes similaires. "
                "Les mots-clés aident à interpréter chaque groupe."
            )

        except ValueError as erreur:
            st.error(f"Erreur lors de la détection : {erreur}")


elif page == "Tendances":
    st.title("📈 Tendances des publications")
    st.write("Les mots les plus fréquents dans le dataset.")

    from sklearn.feature_extraction.text import CountVectorizer

    textes = df["text"].dropna().astype(str)

    if textes.empty:
        st.warning("Aucun texte disponible.")
    else:
        vectorizer = CountVectorizer(
            strip_accents="unicode",
            max_features=20
        )
        matrice = vectorizer.fit_transform(textes)
        frequences = matrice.sum(axis=0).A1

        tendances = pd.DataFrame({
            "Mot": vectorizer.get_feature_names_out(),
            "Fréquence": frequences
        }).sort_values("Fréquence", ascending=False)

        fig = px.bar(
            tendances.head(10).sort_values("Fréquence"),
            x="Fréquence",
            y="Mot",
            orientation="h",
            title="Top 10 des mots fréquents"
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(tendances.head(10), use_container_width=True)

elif page == "Publications":
    st.header("🔎 Explorer les publications")
    sentiment = st.selectbox(
        "Filtrer par sentiment",
        ["Tous", "Négatif", "Neutre", "Positif"]
    )
    recherche = st.text_input("Rechercher un mot")

    resultat = df.copy()

    if sentiment != "Tous":
        resultat = resultat[resultat["sentiment"] == sentiment]

    if recherche:
        resultat = resultat[
            resultat["text"].str.contains(recherche, case=False, na=False)
        ]

    st.write(f"{len(resultat)} publication(s)")
    st.dataframe(
        resultat[["text", "sentiment"]],
        use_container_width=True,
        hide_index=True
    )
