# Livrable 2 — Architecture, pipeline et visualisation

Module Fouille de données massives. Projet SocialPulse.  
Le chemin exécuté est : JSONL, bronze Parquet, silver nettoyé, Spark, modèle et ACP / K-means, écran Streamlit.

## 1. Ingestion

**Outil retenu : batch Python** (`pipeline/ingestion.py`).

La source est un dump historique déjà annoté, pas un flux. Le batch est donc le mode qui correspond aux fichiers. Le script lit les neuf JSONL (trois langues, trois découpages), écrit le brut dans le bucket MinIO `socialpulse` sous `bronze/tweets.parquet`, puis le texte nettoyé sous `silver/tweets.parquet`.

Résultat mesuré : 9 099 lignes en bronze, 9 099 en silver, 0 texte vide retiré.

Un micro-batch ou un streaming se justifierait pour une API qui pousse des messages en continu. Cette API n’est pas dans le projet, donc ces deux modes ne sont pas lancés.

## 2. Stockage

**Outil retenu : MinIO, API S3, bucket `socialpulse`.**

Parquet reste le format des objets. MinIO est un stockage objet : la même API qu’Amazon S3. L’ingestion écrit `s3a://socialpulse/bronze/tweets.parquet` et `s3a://socialpulse/silver/tweets.parquet`. Spark lit le silver et écrit le gold dans ce bucket. La console est sur `http://127.0.0.1:9001`. Le serveur tourne sur cette machine pour la démo. Changer l’endpoint enverrait les mêmes objets vers un bucket cloud.

| Niveau | Contenu |
| --- | --- |
| Bronze | Texte d’origine, label, langue, découpage |
| Silver | Même schéma, texte nettoyé |
| Gold | Comptages Spark, mots fréquents, coordonnées ACP, thèmes |

## 3. Traitement

**Outil retenu : Apache Spark 4.3, master `local[*]`, Java Temurin 21** (`pipeline/spark_traitement.py`).

Le job lit les 9 099 lignes silver. Deux calculs y sont faits :

- un `groupBy` sur la langue et le label, qui donne les effectifs de sentiment (1 011 textes par classe et par langue) ;
- un `flatMap` puis un `reduceByKey` sur les mots, qui donne le top 30 par langue. C’est le schéma MapReduce : émettre des paires (mot, 1), puis additionner.

Le mode local exécute ce programme sur les cœurs de la machine. Sur un cluster, on changerait le master, pas le calcul.

## 4. Réduction des données

**Outils retenus : ACP (`PCA`, deux axes) et K-means (k = 4), une langue à la fois** (`pipeline/reduction.py`).

Le calcul porte sur les 1 839 textes d’entraînement de chaque langue. Le K-means regroupe dans l’espace TF-IDF. L’ACP ne sert qu’à projeter ces textes sur un graphique. Mélanger les trois langues produirait des groupes par langue, pas par sujet.

Variance expliquée par les deux axes : 2,12 % en français, 1,16 % en anglais, 2,06 % en arabe. C’est attendu pour des textes courts : le graphique montre les groupes, il ne résume pas le corpus.

Thèmes obtenus :

- Français : écologie et énergie (1 364 textes), réchauffement climatique (184), développement durable (104), biodiversité et décision politique (187).
- Anglais : conversation du quotidien. Les groupes tournent autour de moments (`friday`, `tomorrow`, `saturday`) plus que d’un sujet d’actualité.
- Arabe : un grand groupe de noms souvent cités, puis des groupes plus petits (actualité égyptienne, politique américaine, jeu Pokémon).

La fouille supervisée est séparée de ce regroupement. Un modèle par langue, TF-IDF (1–2 grammes, 10 000 traits) et régression logistique, est entraîné sur le silver et évalué sur le test, qui n’a pas servi à l’apprentissage.

| Langue | Accuracy test | Macro-F1 test |
| --- | ---: | ---: |
| Français | 0,558 | 0,555 |
| Anglais | 0,494 | 0,488 |
| Arabe | 0,431 | 0,430 |

Le hasard pour trois classes équilibrées est 0,333. Les trois modèles sont au-dessus. Le test compte 870 textes par langue, soit 290 par classe. F1 par classe sur le test : français 0,642 / 0,550 / 0,472, anglais 0,548 / 0,399 / 0,518, arabe 0,467 / 0,365 / 0,458 (négatif, neutre, positif).

## 5. Visualisation

**Outil retenu : Python, Streamlit et Plotly** (`app.py`).

L’écran lit les fichiers produits par le pipeline. Il ne recalcule pas les comptages Spark ni les thèmes.

| Page | Ce qu’elle montre |
| --- | --- |
| Accueil | 9 099 publications, 3 langues, effectifs Spark, scores de test |
| Analyse des sentiments | Métriques par classe et classement d’un texte saisi |
| Détection des thèmes | Mots des 4 thèmes et projection ACP |
| Tendances | Top des mots calculé par Spark |
| Publications | Filtre par langue, sentiment et mot |
| Pipeline | Les étapes, les outils et les volumes |

## 6. Relancer

Depuis le dossier du projet, avec le Python de l’environnement virtuel :

```bash
python executer_pipeline.py
streamlit run app.py
```

## 7. Limites

- 9 099 tweets annotés ne sont pas le débit d’un réseau social. L’expérience est faite sur un extrait mesurable.
- Le stockage est MinIO, API S3, bucket `socialpulse`, lancé sur cette machine. Spark lit ce bucket en `s3a://`. Le calcul reste en `local[*]` : le cluster de calcul n’est pas déployé.
- Il n’y a pas de date dans le jeu, donc pas de courbe dans le temps.
- L’anglais et l’arabe restent plus difficiles que le français. Un texte très court, avec des noms propres, se prête mal à un modèle linéaire.
- Quelques entités HTML (`&amp;`) restent visibles dans certains textes.
