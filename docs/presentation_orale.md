# Présentation orale — SocialPulse

À dire dans l’ordre de la fiche. Environ six minutes, puis la démo.

## 1. Contexte et 3 V

Je travaille sur des publications de réseaux sociaux. Le projet s’appelle SocialPulse : des tweets en français, en anglais et en arabe. Je veux en sortir le sentiment, négatif, neutre ou positif, et les thèmes de chaque langue.

C’est un sujet big data par le type de données, pas par les 9 099 lignes que j’ai sur la machine.

- **Volume.** Twitter produit beaucoup plus que ça. J’utilise un extrait annoté, Cardiff NLP, pour pouvoir mesurer le modèle. Le Parquet et Spark liraient un fichier plus grand sans changer le programme.
- **Vélocité.** Les messages arrivent en continu sur la plateforme. Mon fichier, lui, est figé. J’ai donc ingéré en batch.
- **Variété.** Texte libre, trois langues, trois classes, avec des liens et des mentions. Le français de ce jeu parle d’écologie, l’anglais est de la conversation, l’arabe cite des personnes et des lieux.

## 2. Problématique, solution, outils

La question : comment passer de ces textes courts à une opinion et à des thèmes, de façon reproductible ?

La chaîne est : JSONL, Parquet bronze, Parquet silver nettoyé, Spark, puis deux analyses, puis Streamlit.

- **Ingestion en batch**, parce que la source n’est pas un flux.
- **Stockage MinIO**, API S3, bucket `socialpulse`. Bronze, silver et gold sont des préfixes. La console est sur le port 9001. Le même code viserait un bucket cloud en changeant l’adresse. Le calcul Spark, lui, reste en local.
- **Spark 4.3 en local**, avec Java 21. `groupBy` pour les sentiments, `reduceByKey` pour les mots. C’est le MapReduce. Spark a lu 9 099 lignes.
- **Réduction** : K-means, 4 groupes, dans l’espace TF-IDF, une langue à la fois. L’ACP à deux axes sert au graphique. Elle n’explique que 2,12 % de la variance en français, 1,16 % en anglais, 2,06 % en arabe.
- **Fouille** : TF-IDF et régression logistique, un modèle par langue, évalué sur le test.
- **Visualisation** : Streamlit et Plotly, qui lisent les fichiers déjà calculés.

## 3. Les données

Source : `cardiffnlp/tweet_sentiment_multilingual`.

- 9 099 textes après nettoyage, aucun texte vide retiré.
- 3 033 par langue.
- Train 5 517, validation 972, test 2 610.
- 1 011 textes par classe et par langue : le jeu est équilibré.
- Labels : 0 négatif, 1 neutre, 2 positif.
- Pas de date, pas d’auteur, pas de likes.

Sur le test, 870 textes par langue, 290 par classe. Macro-F1 : **0,555 en français, 0,488 en anglais, 0,430 en arabe**. Le hasard est à 0,333. Le français est le plus stable. L’arabe baisse entre la validation (0,595) et le test (0,430). La classe neutre est la plus faible en anglais et en arabe.

Thèmes français : écologie et énergie (1 364 textes), climat (184), développement durable (104), biodiversité (187). Spark retrouve les mêmes mots : `ecologie` 301 fois, `climatique` 295, `énergie` 242.

## 4. Démonstration

Lancer d’abord, si l’écran n’est pas ouvert :

```bash
streamlit run app.py
```

Puis, dans l’ordre Source, Ingestion, Stockage, Analyse, Visualisation :

1. **Pipeline.** Montrer le bucket MinIO `socialpulse` (console, port 9001), 9 099 lignes silver, 9 099 lignes lues par Spark, master `local[*]`, et le tableau des outils.
2. **Accueil.** Montrer les trois langues et les barres de sentiment, toutes à 1 011, puis le tableau des scores de test.
3. **Tendances**, langue Français. Dire que ce top vient du `reduceByKey`, pas d’un recalcul dans la page.
4. **Détection des thèmes**, langue Français. Lire les quatre thèmes, puis le nuage ACP. Rappeler que deux axes n’expliquent que 2,1 % de la variance.
5. **Analyse des sentiments**, langue Français. Montrer le F1 du négatif, 0,642. Taper : « Catastrophe écologique, les océans sont en danger. » Le modèle répond **Négatif**.
6. **Publications.** Filtrer Français et chercher `éoliennes` pour montrer les textes derrière les thèmes.

## Phrase de fin

J’ai un pipeline mesuré sur un extrait annoté de 9 099 tweets. L’ingestion est en batch parce que le fichier est figé. Le lac est dans MinIO, API S3. Spark lit `s3a://socialpulse/...` et le calcul reste en local. Les scores sont au-dessus du hasard, et le français est le seul jeu où les thèmes sont nets.
