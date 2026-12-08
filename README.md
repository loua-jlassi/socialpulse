# SocialPulse — tout ce qu’il faut pour comprendre et présenter

Module Fouille de données massives, Master IA, M2.  
Projet individuel. Sujet : les réseaux sociaux.

Lis ce fichier du début à la fin une fois. Le jour de la soutenance, tu suis la partie « Les 12 diapos » puis la partie « La démo ».

Les diapos sont dans `docs/slides/SocialPulse_presentation.pdf`.  
L’écran du projet : http://127.0.0.1:8501  
La console du stockage : http://127.0.0.1:9001

---

## 1. Le projet en une minute

SocialPulse lit des tweets courts en français, en anglais et en arabe. Il en sort deux choses :

- le **sentiment** : négatif, neutre ou positif ;
- les **thèmes** : de quoi parlent les textes de chaque langue.

Le professeur ne veut pas seulement un modèle. Il veut une **chaîne**, dans cet ordre :

**Source → Ingestion → Stockage → Analyse → Visualisation**

Concrètement :

1. La source, ce sont des fichiers JSONL déjà annotés (Cardiff NLP).
2. L’ingestion les copie dans un stockage, d’abord bruts, puis nettoyés.
3. Le stockage est MinIO, un espace de fichiers avec la même API qu’Amazon S3.
4. Spark compte les sentiments et les mots. Un modèle prédit le sentiment. Un K-means trouve les thèmes.
5. Un écran Streamlit montre tout ça. Il ne recalcule rien : il lit ce qui a déjà été produit.

Tu as **9 099 tweets**. Ce n’est pas le débit de Twitter. C’est un extrait annoté, choisi pour pouvoir mesurer si le modèle a raison. Tu le dis toi-même, dès le début. Ce n’est pas un oubli.

---

## 2. Les mots à connaître

Tu dois pouvoir les dire sans lire.

| Mot | Ce que tu dis |
| --- | --- |
| **Les 3 V** | Volume, vélocité, variété. C’est ce qui fait qu’un sujet est du big data. |
| **Volume** | La quantité. Ici 9 099 lignes. Un réseau social en produit beaucoup plus. Le programme lirait un fichier plus grand sans être réécrit. |
| **Vélocité** | La vitesse d’arrivée. Sur Twitter, les messages arrivent tout le temps. Mon fichier, lui, est déjà fini. |
| **Variété** | Des formes différentes. Ici du texte libre, trois langues, des liens, des mentions. |
| **Batch** | On traite un fichier d’un coup, pas message par message. |
| **Micro-batch** | Des petits paquets, toutes les quelques secondes. Utile seulement si une API envoie des messages en continu. |
| **Streaming** | Le flux en direct, message par message. Même raison : il faudrait une API live. Je ne l’ai pas. |
| **JSONL** | Un fichier texte : une publication par ligne, en JSON. |
| **Parquet** | Un format de fichier en colonnes, fait pour Spark et pour les lacs de données. |
| **Bronze** | La copie brute, telle qu’elle arrive. Rien n’est modifié. |
| **Silver** | La même donnée, nettoyée. J’enlève les liens, les `@mentions` et les caractères mal décodés. |
| **Gold** | Les résultats : comptages, mots fréquents, thèmes, graphique. |
| **MinIO** | Un stockage objet. On y dépose des fichiers dans un **bucket**, comme sur Amazon S3. |
| **Bucket `socialpulse`** | Le « dossier » racine. Dedans : `bronze/`, `silver/`, `gold/`. |
| **s3a://** | L’adresse que Spark utilise pour lire MinIO. Exemple : `s3a://socialpulse/silver/tweets.parquet`. |
| **Spark** | Le moteur qui compte sur les données. Ici il tourne sur ma machine (`local[*]`), pas sur un cluster. |
| **MapReduce** | L’idée de Spark pour les mots : on émet `(mot, 1)`, puis on additionne. Dans le code : `flatMap` puis `reduceByKey`. |
| **groupBy** | On regroupe. Ici : par langue et par sentiment, pour compter. |
| **TF-IDF** | Une façon de transformer un texte en nombres, en donnant plus de poids aux mots qui caractérisent un texte. |
| **Régression logistique** | Le modèle qui dit négatif, neutre ou positif. Un modèle par langue. |
| **K-means** | Il range les textes en 4 groupes, selon les mots qu’ils partagent. Ce sont les thèmes. |
| **ACP** | Elle projette les textes sur 2 axes pour pouvoir les dessiner. Elle ne sert qu’au graphique. |
| **Macro-F1** | Une note de qualité du modèle, entre 0 et 1. Le hasard, pour 3 classes, vaut 0,333. |
| **Jeu de test** | Des textes que le modèle n’a pas vus pendant l’apprentissage. C’est là qu’on mesure. |

---

## 3. Ce que la fiche demande, et où c’est

| La fiche | C’est fait où | Phrase si on te demande |
| --- | --- | --- |
| Choix du sujet | Tweets multilingues | Le texte est court, bruité, en plusieurs langues. Il faut une chaîne, pas un tableau. |
| Problématique | Opinion + thèmes | Comment passer de ces textes à une opinion et à des thèmes, de façon reproductible ? |
| Les 3 V | Volume, vélocité, variété | La variété est le V le plus net. Le volume et la vélocité, je les explique avec l’extrait. |
| Ingestion | `pipeline/ingestion.py`, en **batch** | Le fichier est figé. Le batch est le mode qui correspond. |
| Stockage distribué | **MinIO**, bucket `socialpulse` | API S3. Bronze, silver, gold. Le même code viserait un cloud en changeant l’adresse. |
| Traitement | `pipeline/spark_traitement.py` | `groupBy` pour les sentiments, `reduceByKey` pour les mots. 9 099 lignes lues. |
| Réduction | `pipeline/reduction.py` | K-means, k = 4, et ACP à 2 axes. Une langue à la fois. |
| Visualisation | `app.py`, Streamlit et Plotly | L’écran lit les fichiers déjà calculés. |

Tu n’as pas à lancer le pipeline devant le professeur. Les fichiers sont déjà dans MinIO. Tu **montres** le résultat de chaque étape.

---

## 4. Les chiffres à avoir en tête

- **9 099** textes. **3 033** par langue. **0** texte perdu au nettoyage.
- Découpage : train **5 517**, validation **972**, test **2 610**.
- **1 011** textes par classe et par langue. Le jeu est équilibré.
- Labels : **0** négatif, **1** neutre, **2** positif.
- Pas de date, pas d’auteur, pas de nombre de likes. On ne fait donc pas de courbe dans le temps.
- Test : **870** textes par langue, **290** par classe.
- Hasard : **0,333**.
- Macro-F1 sur le test : français **0,555**, anglais **0,488**, arabe **0,430**.
- F1 du négatif en français : **0,642**.
- Thèmes français (train, 1 839 textes) :
  - écologie et énergie : **1 364**
  - réchauffement climatique : **184**
  - développement durable : **104**
  - biodiversité et décision politique : **187**
- Mots que Spark retrouve en français : `ecologie` 301, `climatique` 295, `énergie` 242.
- L’ACP à deux axes explique peu : **2,12 %** en français, **1,16 %** en anglais, **2,06 %** en arabe. C’est normal pour des textes courts. Le graphique montre les groupes. Il ne résume pas tout le corpus.

---

## 5. Avant d’entrer

Dans le dossier du projet, avec le terminal :

```bash
cd /Users/louajlassi/Desktop/SocialPulse
source .venv/bin/activate
python demarrer_stockage.py
streamlit run app.py
```

Puis ouvre trois fenêtres, dans cet ordre, et laisse-les ouvertes :

1. Les diapos : `docs/slides/SocialPulse_presentation.pdf`
2. La console MinIO : http://127.0.0.1:9001  
   Utilisateur : `socialpulse`  
   Mot de passe : `socialpulse-secret`  
   Entre dans le bucket **socialpulse**. Tu dois voir `bronze`, `silver`, `gold`.
3. L’écran : http://127.0.0.1:8501

Si l’écran dit que les résultats ne sont pas là, le bucket n’est pas démarré. Relance `python demarrer_stockage.py`, puis rafraîchis la page. Tu n’as pas besoin de relancer tout le pipeline.

---

## 6. Les 12 diapos

Tu parles environ **6 minutes**. Une diapo, deux ou trois phrases. Tu ne lis pas tout ce qui est écrit. Ensuite tu passes à la démo.

### Diapo 1 — titre

**À l’écran.** SocialPulse. Sentiment et thèmes, français, anglais, arabe.

**Tu dis.** « Je m’appelle … Mon projet s’appelle SocialPulse. Je travaille sur des publications de réseaux sociaux, en trois langues. Je veux en sortir le sentiment, et les thèmes. »

### Diapo 2 — le sujet

**À l’écran.** Tweets courts, trois langues, sentiment, thèmes, source Cardiff NLP.

**Tu dis.** « Ce sont des textes courts, libres, avec des liens et des mentions. On ne peut pas les mettre dans un simple tableau. Il faut une chaîne : ingérer, stocker, fouiller, montrer. »

### Diapo 3 — les 3 V

**À l’écran.** Volume, vélocité, variété.

**Tu dis.** « C’est du big data par le type de données, pas parce que j’ai 9 099 lignes.  
Le volume : Twitter produit bien plus. J’utilise un extrait annoté pour pouvoir mesurer le modèle.  
La vélocité : sur la plateforme les messages arrivent en continu. Mon fichier est figé, donc j’ingère en batch.  
La variété : c’est le V le plus net. Texte libre, trois langues, trois classes. »

### Diapo 4 — problématique

**À l’écran.** La question, puis la réponse : MinIO, Spark, un modèle, ACP, K-means, Streamlit.

**Tu dis.** « La question : comment dégager l’opinion et les thèmes de ces textes, de façon reproductible, de la source jusqu’à l’écran ?  
La réponse, c’est cette chaîne. Je la montre juste après. »

### Diapo 5 — architecture

**À l’écran.** Le schéma, puis la phrase sur le batch et MinIO.

**Tu dis, en suivant le schéma de gauche à droite.** « Les JSONL entrent en batch. MinIO garde trois niveaux : bronze brut, silver nettoyé, gold pour les résultats. Spark lit le silver à l’adresse `s3a://socialpulse`. Ensuite deux analyses : le sentiment, et les thèmes. Streamlit affiche. Spark calcule sur ma machine. Le stockage, lui, est déjà au format d’un cloud. »

### Diapo 6 — les données

**À l’écran.** 9 099 textes, 3 033 par langue, les découpages, 1 011 par classe.

**Tu dis.** « Source : Cardiff NLP, `tweet_sentiment_multilingual`. 9 099 textes, autant dans chaque langue, autant dans chaque classe. Le nettoyage n’a retiré personne. Il n’y a pas de date, donc je ne trace pas une évolution dans le temps. Je mesure des fréquences et des thèmes. »

### Diapo 7 — les outils

**À l’écran.** Le tableau ingestion, MinIO, Spark, modèle, ACP, écran.

**Tu dis, ligne par ligne, une phrase.**  
« Batch, parce que le fichier n’est pas un flux.  
MinIO, parce que c’est un stockage objet, la même API que S3.  
Spark, pour le MapReduce : `groupBy` et `reduceByKey`.  
Un modèle TF-IDF et régression logistique par langue, jugé sur le test.  
K-means pour les groupes, ACP seulement pour le dessin, une langue à la fois. Sinon les groupes sépareraient les langues, pas les sujets.  
Streamlit lit les fichiers. Il ne recalcule pas. »

### Diapo 8 — les scores

**À l’écran.** Hasard 0,333. Français 0,555. Anglais 0,488. Arabe 0,430.

**Tu dis.** « Le hasard est à 0,333. Les trois modèles sont au-dessus. Le français est le plus stable. L’arabe est le plus difficile : textes courts, noms propres. La classe neutre est la plus faible en anglais et en arabe. Ces notes sont sur le test, des textes que le modèle n’a pas appris. »

### Diapo 9 — les thèmes

**À l’écran.** Les quatre thèmes français, et la variance de l’ACP.

**Tu dis.** « En français, un grand groupe écologie et énergie, 1 364 textes, puis le climat, le développement durable, et la biodiversité. Spark retrouve les mêmes mots. En anglais, c’est de la conversation, des jours de la semaine. En arabe, des noms de personnes et de lieux. L’ACP n’explique que 2 % de la variance. Je le dis avant qu’on me le demande : avec des textes courts, deux axes ne résument pas le corpus. Le regroupement, lui, est fait dans l’espace TF-IDF. »

### Diapo 10 — l’écran

**À l’écran.** La liste des pages.

**Tu dis.** « Je vais maintenant montrer la chaîne en vrai : la source, l’ingestion, le stockage, l’analyse, puis l’écran. »

Tu passes à la démo. La diapo 11 peut rester affichée pendant que tu montres l’ordinateur, ou tu la passes vite en disant « je suis cet ordre ».

### Diapo 11 — l’ordre de la démo

Tu ne la commentes pas longtemps. Tu fais les 6 étapes de la partie suivante.

### Diapo 12 — à retenir

Tu y reviens **après** la démo.

**Tu dis.** « J’ai un pipeline mesuré sur 9 099 tweets annotés. L’ingestion est en batch parce que le fichier est figé. Le lac est dans MinIO, API S3. Spark lit ce bucket, et le calcul reste en local. Les scores sont au-dessus du hasard, et le français est le seul jeu où les thèmes sont nets. »

---

## 7. La démo, dans l’ordre du professeur

Le professeur veut voir : **Source, Ingestion, Stockage, Analyse, Visualisation.**  
Tu fais exactement ça. Tu parles en montrant. Tu ne relances pas les calculs.

### Étape A — Source

Ouvre le dossier `data_official` dans le projet. Montre un fichier, par exemple `train_fr.jsonl`.

**Tu dis.** « Voici la source. Un fichier JSONL : une publication par ligne, avec le texte et le label. Trois langues, trois découpages. C’est un jeu public, déjà annoté, de Cardiff NLP. »

Tu n’ouvres pas les neuf fichiers. Un seul suffit.

### Étape B — Ingestion

Retour sur l’écran Streamlit, page **Pipeline** (menu de gauche).

**Tu dis.** « L’ingestion est un batch Python. Elle lit ces JSONL et écrit deux Parquet. 9 099 lignes en bronze, 9 099 en silver, zéro texte vide retiré. J’ai choisi le batch parce que la source est un dump, pas un flux. »

Montre dans le tableau les lignes Ingestion et Nettoyage, et le chiffre **9 099**.

### Étape C — Stockage

Passe à la console MinIO, http://127.0.0.1:9001, bucket **socialpulse**.

Clique `bronze`, puis reviens, clique `silver`, puis `gold`.

**Tu dis.** « Le stockage est MinIO. C’est un stockage objet, la même API qu’Amazon S3. Le bucket s’appelle socialpulse.  
Bronze : le texte d’origine.  
Silver : le texte nettoyé.  
Gold : ce que Spark et le K-means ont produit, les comptages, les mots, les thèmes.  
Spark lit ces objets à l’adresse s3a://socialpulse. Si je changeais l’adresse du serveur, le même code écrirait dans un bucket cloud. Le serveur, pour la démo, tourne sur cette machine. »

### Étape D — Analyse

Reviens sur Streamlit. Quatre pages, dans cet ordre.

**1. Pipeline, le bas de la page.**  
Montre « Lignes lues par Spark : 9099 » et « Master Spark : local[*] ».

**Tu dis.** « Spark a lu les 9 099 lignes du silver. `groupBy` pour les sentiments, `reduceByKey` pour les mots. C’est le MapReduce. Le master est local : le calcul est sur cette machine. »

**2. Page Tendances.** Dans Langue, choisis **Français**.

**Tu dis.** « Ce top vient du `reduceByKey` de Spark. La page ne recalcule pas. On voit écologie, climatique, énergie. Ça annonce les thèmes. »

**3. Page Détection des thèmes.** Langue **Français**.

**Tu dis.** « K-means, 4 groupes, dans l’espace TF-IDF.  
Thème 1, écologie et énergie, 1 364 textes.  
Thème 2, le réchauffement climatique, 184.  
Thème 3, le développement durable, 104.  
Thème 4, biodiversité et décision politique, 187.  
Le nuage, c’est l’ACP. Deux axes n’expliquent que 2,1 % de la variance. Le graphique sert à voir les groupes. »

**4. Page Analyse des sentiments.** Langue **Français**.

Montre le F1 du négatif, **0,642**.  
Dans la zone de texte, tape exactement :

`Catastrophe écologique, les océans sont en danger.`

**Tu dis.** « Le modèle n’a pas vu cette phrase. Il répond Négatif. Il a été entraîné sur le silver, et noté sur le test. »

### Étape E — Visualisation

Tu es déjà sur l’écran. Termine par la page **Publications**.

Langue **Français**. Dans la recherche, tape `éoliennes`.

**Tu dis.** « L’écran est en Python, Streamlit et Plotly. Ici je retrouve les textes derrière le thème de l’énergie. Le filtre lit le silver. Rien n’est recalculé dans la page. »

Puis **Accueil**, rapidement, si tu ne l’as pas encore montré.

**Tu dis.** « Les trois langues, et les barres de sentiment, toutes à 1 011. Le tableau, ce sont les scores de test. »

### Fin

Reviens à la diapo 12 et dis la phrase de la fin.

---

## 8. Si le professeur pose une question

**Pourquoi pas de streaming ?**  
« La source est un fichier déjà écrit. Un flux n’aurait de sens qu’avec une API qui pousse des tweets en direct. Je n’ai pas cette API. Le batch est le choix qui correspond aux données. »

**MinIO, ce n’est pas un vrai cloud.**  
« C’est un stockage objet, avec l’API S3. Bronze, silver et gold sont des préfixes dans le bucket. Spark lit `s3a://`. Pour viser Amazon S3, je change l’adresse et les clés, pas le programme. Pour la soutenance, le serveur tourne ici, pour que la démo ne dépende pas d’Internet. »

**Pourquoi Spark en local ?**  
« Le job est le même que sur un cluster. Ce qui change, c’est le master. Ici `local[*]`, donc les cœurs de cette machine. Il a lu 9 099 lignes. »

**9 099 lignes, ce n’est pas du big data.**  
« Le volume de la démo est un extrait annoté. Le sujet, lui, est du big data par la variété du texte et par le débit réel d’un réseau social. Le format Parquet et le job Spark ne sont pas limités à cette taille. »

**Pourquoi l’ACP explique si peu ?**  
« Des tweets, c’est peu de mots, et le TF-IDF a des milliers de colonnes. Deux axes ne peuvent pas tout garder. Je m’en sers pour le dessin. Les thèmes viennent du K-means, pas de l’ACP. »

**Pourquoi un modèle par langue ?**  
« Si je mélange les trois langues, les groupes se séparent par langue. Je veux des sujets, donc je calcule langue par langue. »

**Les scores sont faibles.**  
« Ils sont au-dessus du hasard, 0,333. Le français tient. L’anglais et l’arabe sont plus durs : textes très courts, et beaucoup de noms propres. Je ne les cache pas. »

**C’est quoi la différence bronze / silver ?**  
« Bronze, je ne touche à rien. Silver, j’enlève les URL, les mentions, et je répare les apostrophes mal décodées. Les modèles et Spark utilisent le silver. »

---

## 9. Ce que tu déposes

- `docs/livrable1_etude_prealable.pdf` — sujet, problématique, sources et 3 V.
- `docs/livrable2_architecture.pdf` — ingestion, MinIO, Spark, ACP, K-means, écran.
- `docs/slides/SocialPulse_presentation.pdf` — les diapos.

Le jour J, tu ne lis pas ces PDF. Tu suis les parties 6 et 7 de ce fichier.
