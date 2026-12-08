# SocialPulse — étude préalable et architecture

Module Fouille de données massives. Projet individuel. Sujet : les réseaux sociaux.

## 1. Choix du sujet

Le projet s’appelle SocialPulse. Il porte sur des publications courtes issues de Twitter, en français, en anglais et en arabe. Deux questions sont traitées ensemble :

- le sentiment exprimé : négatif, neutre ou positif ;
- les thèmes qui reviennent dans chaque langue.

Ce sujet correspond au module. Le texte est court, non structuré, bruité (mentions, liens, mots outils) et rédigé dans plusieurs langues. Ce sont des propriétés typiques des données de réseaux sociaux, et elles justifient une chaîne de fouille plutôt qu’un simple tableau de bord.

## 2. Problématique

Comment dégager l’opinion et les thèmes d’un corpus de publications courtes, multilingues et non structurées, avec un pipeline reproductible de la source jusqu’à la visualisation ?

## 3. Solution

La solution est un lac de données local en trois niveaux, puis deux analyses.

1. La source est le jeu annoté Cardiff NLP `tweet_sentiment_multilingual`, déjà découpé en train, validation et test.
2. L’ingestion est un batch : les JSONL sont copiés tels quels en Parquet (bronze), puis nettoyés (silver).
3. Spark calcule les effectifs de sentiment et les mots fréquents.
4. Une régression logistique sur TF-IDF prédit le sentiment, avec un modèle par langue.
5. Une ACP et un K-means, calculés séparément pour chaque langue, dégagent des thèmes.
6. Streamlit affiche ces résultats et permet de classer un texte saisi.

Le nettoyage retire les URL, les mentions `@…` et les échappements littéraux du type `\u2019`, qui sont des apostrophes mal décodées dans le fichier d’origine. Les modèles et les thèmes sont calculés sur ce texte nettoyé.

## 4. Source et les trois V

Source : [cardiffnlp/tweet_sentiment_multilingual](https://huggingface.co/datasets/cardiffnlp/tweet_sentiment_multilingual), configurations french, english et arabic. Le script `prepare_datasets.py` télécharge les fichiers. Les labels d’origine sont conservés : 0 négatif, 1 neutre, 2 positif.

Volume mesuré après ingestion :

| Découpage | Textes |
| --- | ---: |
| Train | 5 517 |
| Validation | 972 |
| Test | 2 610 |
| Total | 9 099 |

Chaque langue compte 3 033 textes. Chaque classe compte 1 011 textes par langue : le jeu est équilibré. Aucun texte n’a été perdu au nettoyage.

**Volume.** Un réseau social produit bien plus que 9 099 messages. Ce corpus est un extrait déjà annoté, choisi parce qu’il permet de mesurer un modèle. Le format Parquet et le job Spark ne dépendent pas de cette taille : le même enchaînement lit un fichier plus grand.

**Vélocité.** Sur la plateforme, les messages arrivent en continu. Ici, la source est un fichier figé. L’ingestion réellement exécutée est donc un batch. Un micro-batch ou un flux n’aurait de sens qu’avec une API live, qui n’est pas disponible dans ce projet.

**Variété.** C’est le V le plus net. Le texte est libre, court, dans trois langues et trois classes. Le français de ce jeu parle surtout d’écologie et d’énergie. L’anglais est de la conversation générale. L’arabe mêle actualité, personnalités et loisirs. Les URL, les mentions et les échappements ajoutent du bruit.

Le jeu ne contient ni date, ni auteur, ni nombre de likes. La page Tendances montre donc des fréquences de mots, pas une évolution dans le temps.

## 5. Architecture et justification des outils

Le chemin de la démo est : source JSONL, bronze Parquet, silver nettoyé, Spark, modèle et ACP / K-means, écran Streamlit.

| Étape | Outil retenu | Pourquoi |
| --- | --- | --- |
| Ingestion | Python, batch | La source est un dump historique, pas un flux. |
| Stockage | MinIO, API S3, bucket `socialpulse` | Parquet bronze, silver et gold dans le bucket. Spark lit `s3a://socialpulse/...`. La console est sur le port 9001. |
| Traitement | Spark 4.3, master `local[*]`, Java Temurin 21 | `groupBy` pour les sentiments, `reduceByKey` pour les mots. C’est le MapReduce demandé. Le mode local exécute le même programme qu’un cluster ; seul le master change. |
| Fouille supervisée | TF-IDF (1–2 grammes, 10 000 traits) et régression logistique | Modèle simple, un par langue, évalué sur le test qui n’a pas servi à l’apprentissage. |
| Réduction | ACP (`PCA`, 2 axes) et K-means (k = 4) | L’ACP sert à projeter les textes. Le K-means regroupe dans l’espace TF-IDF. Une langue à la fois, sinon les groupes séparent les langues et non les sujets. |
| Visualisation | Streamlit et Plotly | Lecture directe des Parquet et des métriques produits par le pipeline. |

Spark a lu 9 099 lignes silver. Java 25 est installé sur la machine, mais le job utilise Java 21, version attendue par Spark 4.

## 6. Résultats mesurés

Hasard pour trois classes équilibrées : 0,333. Les trois modèles sont au-dessus.

| Langue | Accuracy validation | Macro-F1 validation | Accuracy test | Macro-F1 test |
| --- | ---: | ---: | ---: | ---: |
| Français | 0,608 | 0,607 | 0,558 | 0,555 |
| Anglais | 0,528 | 0,522 | 0,494 | 0,488 |
| Arabe | 0,596 | 0,595 | 0,431 | 0,430 |

Le test compte 870 textes par langue, 290 par classe. F1 par classe sur le test :

| Langue | Négatif | Neutre | Positif |
| --- | ---: | ---: | ---: |
| Français | 0,642 | 0,550 | 0,472 |
| Anglais | 0,548 | 0,399 | 0,518 |
| Arabe | 0,467 | 0,365 | 0,458 |

Le français est le plus stable. L’arabe chute entre la validation et le test : le modèle retient mal des textes courts et des noms propres. La classe neutre est la plus difficile en anglais et en arabe.

L’ACP à deux axes explique peu de variance, ce qui est attendu pour du TF-IDF de textes courts : 2,12 % en français, 1,16 % en anglais, 2,06 % en arabe. Le graphique sert à voir les groupes. Il ne résume pas le corpus. Le regroupement, lui, est fait dans l’espace TF-IDF, sur les 1 839 textes d’entraînement de chaque langue.

Thèmes obtenus (mots les plus proches du centre) :

- Français : écologie et énergie (1 364 textes), réchauffement climatique (184), développement durable (104), biodiversité et décision politique (187). Les mots les plus fréquents selon Spark vont dans le même sens : `ecologie` (301), `climatique` (295), `écologie` (284), `énergie` (242).
- Anglais : le corpus est de la conversation du quotidien. Les groupes tournent autour de moments (`friday`, `tomorrow`, `saturday`) plus que d’un sujet d’actualité. C’est une limite du jeu anglais, pas un échec du chargement.
- Arabe : un grand groupe de noms cités souvent (personnalités, lieux), puis des groupes plus petits autour de l’actualité égyptienne, de la politique américaine et du jeu Pokémon.

## 7. Relancer le projet

Depuis le dossier du projet, avec le Python de l’environnement virtuel :

```bash
python executer_pipeline.py
streamlit run app.py
```

`executer_pipeline.py` enchaîne l’ingestion, l’entraînement des trois modèles, le job Spark et la réduction. Il démarre MinIO si besoin. Les modèles sont dans `modeles/`. Le lac est le bucket `socialpulse`.

## 8. Limites, pour la soutenance

- 9 099 tweets annotés ne sont pas le volume d’un réseau social. Le pipeline est dimensionné comme un lac, et l’expérience est faite sur un extrait mesurable.
- Le stockage est MinIO sur cette machine, avec l’API S3. Spark tourne en local : il n’y a pas de cluster de calcul.
- Il n’y a pas de flux temps réel : l’ingestion batch est le choix qui correspond aux fichiers.
- Il n’y a pas de date : on ne trace pas une tendance chronologique.
- Les scores anglais et arabes restent modestes. Un texte très court, avec des noms propres, se prête mal à un modèle linéaire par langue.
- Quelques entités HTML (`&amp;`) restent visibles dans certains textes.
