"""Traitement Spark en local : comptages de sentiments et mots (MapReduce).

Les Parquet sont lus et écrits dans le bucket MinIO, en s3a://.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from socialpulse_commun import LABELS, tokeniser
import stockage

os.environ["PYTHONPATH"] = str(RACINE) + os.pathsep + os.environ.get("PYTHONPATH", "")

from pyspark.sql import functions as F
from pyspark.sql.window import Window


def main() -> None:
    stockage.assurer_bucket()
    if not stockage.existe(stockage.SILVER):
        raise SystemExit("Silver introuvable dans MinIO. Lancez d'abord pipeline/ingestion.py.")

    spark = stockage.session_spark()
    spark.sparkContext.setLogLevel("WARN")

    tweets = spark.read.parquet(stockage.uri(stockage.SILVER))
    n_lignes = tweets.count()

    libelles = F.create_map(
        *[element for code, nom in LABELS.items() for element in (F.lit(int(code)), F.lit(nom))]
    )
    comptages = (
        tweets.groupBy("langue", "label")
        .count()
        .withColumnRenamed("count", "nombre")
        .withColumn("sentiment", libelles[F.col("label")])
        .select("langue", "label", "sentiment", "nombre")
        .orderBy("langue", "label")
    )
    destination_comptages = stockage.uri(stockage.COMPTAGES)
    comptages.coalesce(1).write.mode("overwrite").parquet(destination_comptages)

    mots = tweets.select("langue", "text").rdd.flatMap(
        lambda row: [
            ((row["langue"], mot), 1) for mot in tokeniser(row["langue"], row["text"] or "")
        ]
    )
    reduits = mots.reduceByKey(lambda gauche, droite: gauche + droite)
    frequences = reduits.map(lambda item: (item[0][0], item[0][1], int(item[1]))).toDF(
        ["langue", "mot", "nombre"]
    )
    fenetre = Window.partitionBy("langue").orderBy(F.desc("nombre"), F.asc("mot"))
    top_mots = (
        frequences.withColumn("rang", F.row_number().over(fenetre))
        .filter(F.col("rang") <= 30)
        .drop("rang")
    )
    destination_mots = stockage.uri(stockage.MOTS)
    top_mots.coalesce(1).write.mode("overwrite").parquet(destination_mots)

    stats = {
        "moteur": "Apache Spark",
        "master": "local[*]",
        "stockage": "MinIO",
        "endpoint": stockage.ENDPOINT,
        "bucket": stockage.BUCKET,
        "lignes_lues": int(n_lignes),
        "silver": stockage.uri(stockage.SILVER),
        "comptages": destination_comptages,
        "mots_frequents": destination_mots,
    }
    stockage.ecrire_json(stats, stockage.SPARK_STATS)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    comptages.show(20, truncate=False)
    spark.stop()


if __name__ == "__main__":
    main()
