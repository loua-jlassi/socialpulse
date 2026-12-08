# Livrable 1 — Étude préalable

Module Fouille de données massives, Master IA, M2, semestre 1. Projet individuel.  
Sujet : les réseaux sociaux.

## 1. Choix du sujet et justification

Le projet s’appelle SocialPulse. Il étudie des publications courtes de Twitter en français, en anglais et en arabe, pour en tirer deux informations : le sentiment (négatif, neutre, positif) et les thèmes propres à chaque langue.

Ce sujet est adapté au module. Une publication de réseau social est un texte court, libre, bruité et souvent multilingue. On ne peut pas l’exploiter avec un tableau : il faut une chaîne qui ingère les messages, les stocke, les fouille et les montre.

## 2. Problématique et solution

**Problématique.** Comment dégager l’opinion et les thèmes d’un corpus de publications courtes, multilingues et non structurées, avec un pipeline reproductible de la source jusqu’à la visualisation ?

**Solution.** Un lac en trois niveaux, puis deux analyses.

1. Source : le jeu annoté Cardiff NLP `tweet_sentiment_multilingual`, déjà découpé en train, validation et test.
2. Ingestion en batch : les fichiers JSONL deviennent un Parquet brut (bronze), puis un Parquet nettoyé (silver).
3. Spark calcule les effectifs de sentiment et les mots fréquents.
4. Un modèle par langue (TF-IDF et régression logistique) prédit le sentiment.
5. Une ACP et un K-means, séparés par langue, dégagent les thèmes.
6. Streamlit affiche ces résultats et classe un texte saisi.

Le nettoyage retire les URL, les mentions et les échappements du type `\u2019`. Les modèles et les thèmes utilisent ce texte nettoyé.

## 3. Sources des données, justifiées par les 3 V

Source publique : [cardiffnlp/tweet_sentiment_multilingual](https://huggingface.co/datasets/cardiffnlp/tweet_sentiment_multilingual), configurations french, english et arabic. Le script `prepare_datasets.py` télécharge les fichiers. Les labels d’origine sont conservés : 0 négatif, 1 neutre, 2 positif.

Volume mesuré après ingestion :

| Découpage | Textes |
| --- | ---: |
| Train | 5 517 |
| Validation | 972 |
| Test | 2 610 |
| Total | 9 099 |

Chaque langue compte 3 033 textes. Chaque classe en compte 1 011 par langue : le jeu est équilibré. Le nettoyage n’a retiré aucun texte.

**Volume.** Un réseau social produit bien plus que 9 099 messages. Ce corpus est un extrait déjà annoté, retenu parce qu’il permet de mesurer un modèle. Le Parquet et le job Spark ne dépendent pas de cette taille : le même enchaînement lit un fichier plus grand.

**Vélocité.** Sur la plateforme, les messages arrivent en continu. Ici la source est un fichier figé. L’ingestion exécutée est donc un batch. Un micro-batch ou un flux supposerait une API live, qui n’est pas disponible.

**Variété.** C’est le V le plus net. Le texte est libre, court, en trois langues et trois classes. Dans ce jeu, le français parle surtout d’écologie et d’énergie, l’anglais est de la conversation générale, l’arabe mêle actualité, personnalités et loisirs. Les URL, les mentions et les échappements ajoutent du bruit.

Le jeu ne contient ni date, ni auteur, ni nombre de likes. On ne trace donc pas une évolution dans le temps : on mesure des fréquences et des thèmes.
