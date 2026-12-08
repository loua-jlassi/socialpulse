"""Lac SocialPulse sur MinIO, API compatible S3.

Le bucket `socialpulse` porte le bronze, le silver et le gold.
Spark lit et écrit les mêmes objets en `s3a://socialpulse/...`.
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

from socialpulse_commun import BASE, JAVA_HOME

ENDPOINT = "http://127.0.0.1:9000"
CONSOLE = "http://127.0.0.1:9001"
ACCESS_KEY = "socialpulse"
SECRET_KEY = "socialpulse-secret"
BUCKET = "socialpulse"
REGION = "us-east-1"
DONNEES = BASE / "minio_data"

BRONZE = "bronze/tweets.parquet"
SILVER = "silver/tweets.parquet"
CLUSTERS = "gold/clusters.parquet"
THEMES = "gold/themes.json"
INGESTION = "gold/ingestion_stats.json"
SPARK_STATS = "gold/spark_stats.json"
COMPTAGES = "gold/comptages_sentiment"
MOTS = "gold/mots_frequents"

JARS = BASE / "jars"
JARS_SPARK = {
    "hadoop-aws-3.5.0.jar": (
        "https://repo1.maven.org/maven2/org/apache/hadoop/hadoop-aws/3.5.0/hadoop-aws-3.5.0.jar",
        500_000,
    ),
    "bundle-2.35.4.jar": (
        "https://repo1.maven.org/maven2/software/amazon/awssdk/bundle/2.35.4/bundle-2.35.4.jar",
        600_000_000,
    ),
    "analyticsaccelerator-s3-1.3.1.jar": (
        "https://repo1.maven.org/maven2/software/amazon/s3/analyticsaccelerator/analyticsaccelerator-s3/1.3.1/analyticsaccelerator-s3-1.3.1.jar",
        1_000_000,
    ),
}


def uri(cle: str) -> str:
    return f"s3a://{BUCKET}/{cle}"


def _binaire_minio() -> Path:
    candidats = [
        BASE / "bin" / "minio",
        Path("/opt/homebrew/opt/minio/bin/minio"),
        Path("/usr/local/opt/minio/bin/minio"),
    ]
    for chemin in candidats:
        if chemin.is_file():
            return chemin
    trouve = shutil.which("minio")
    if trouve:
        return Path(trouve)
    raise SystemExit("MinIO est introuvable. Installez-le avec : brew install minio")


def minio_pret() -> bool:
    try:
        with urllib.request.urlopen(ENDPOINT + "/minio/health/live", timeout=1) as reponse:
            return reponse.status == 200
    except Exception:
        return False


def demarrer_minio() -> None:
    """Lance MinIO s'il n'écoute pas encore, puis attend qu'il réponde."""
    if minio_pret():
        return
    DONNEES.mkdir(parents=True, exist_ok=True)
    journal = BASE / "minio.log"
    processus = subprocess.Popen(
        [
            str(_binaire_minio()),
            "server",
            str(DONNEES),
            "--address",
            "127.0.0.1:9000",
            "--console-address",
            "127.0.0.1:9001",
        ],
        env={
            **os.environ,
            "MINIO_ROOT_USER": ACCESS_KEY,
            "MINIO_ROOT_PASSWORD": SECRET_KEY,
        },
        stdout=journal.open("ab"),
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    for _ in range(40):
        if minio_pret():
            return
        if processus.poll() is not None:
            raise SystemExit(f"MinIO s'est arrêté. Voir {journal}")
        time.sleep(0.5)
    raise SystemExit(f"MinIO ne répond pas sur {ENDPOINT}. Voir {journal}")


def client():
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3",
        endpoint_url=ENDPOINT,
        aws_access_key_id=ACCESS_KEY,
        aws_secret_access_key=SECRET_KEY,
        region_name=REGION,
        config=Config(s3={"addressing_style": "path"}, signature_version="s3v4"),
    )


def assurer_bucket() -> None:
    demarrer_minio()
    s3 = client()
    try:
        s3.head_bucket(Bucket=BUCKET)
    except Exception:
        s3.create_bucket(Bucket=BUCKET)


def ecrire_octets(cle: str, contenu: bytes) -> None:
    assurer_bucket()
    client().put_object(Bucket=BUCKET, Key=cle, Body=contenu)


def lire_octets(cle: str) -> bytes:
    assurer_bucket()
    reponse = client().get_object(Bucket=BUCKET, Key=cle)
    return reponse["Body"].read()


def existe(cle: str) -> bool:
    from botocore.exceptions import ClientError

    assurer_bucket()
    try:
        client().head_object(Bucket=BUCKET, Key=cle)
        return True
    except ClientError:
        return False


def existe_prefixe(prefixe: str) -> bool:
    assurer_bucket()
    reponse = client().list_objects_v2(
        Bucket=BUCKET,
        Prefix=prefixe.rstrip("/") + "/",
        MaxKeys=1,
    )
    return reponse.get("KeyCount", 0) > 0


def ecrire_parquet(table: pd.DataFrame, cle: str) -> None:
    tampon = io.BytesIO()
    table.to_parquet(tampon, index=False)
    ecrire_octets(cle, tampon.getvalue())


def lire_parquet(cle: str) -> pd.DataFrame:
    return pd.read_parquet(io.BytesIO(lire_octets(cle)))


def lire_parquet_dossier(prefixe: str) -> pd.DataFrame:
    """Lit les parts Parquet écrits par Spark sous un préfixe."""
    assurer_bucket()
    prefixe = prefixe.rstrip("/") + "/"
    cles = []
    paginator = client().get_paginator("list_objects_v2")
    for page in paginator.paginate(Bucket=BUCKET, Prefix=prefixe):
        for objet in page.get("Contents", []):
            if objet["Key"].endswith(".parquet"):
                cles.append(objet["Key"])
    if not cles:
        raise FileNotFoundError(prefixe)
    return pd.concat([lire_parquet(cle) for cle in cles], ignore_index=True)


def ecrire_json(valeur, cle: str) -> None:
    contenu = json.dumps(valeur, ensure_ascii=False, indent=2).encode("utf-8")
    ecrire_octets(cle, contenu)


def lire_json(cle: str):
    if not existe(cle):
        return None
    return json.loads(lire_octets(cle).decode("utf-8"))


def jars_spark() -> list[Path]:
    """Jars Hadoop S3A et SDK AWS, téléchargés une fois dans jars/."""
    JARS.mkdir(parents=True, exist_ok=True)
    chemins = []
    for nom, (url, taille_min) in JARS_SPARK.items():
        chemin = JARS / nom
        if not chemin.exists() or chemin.stat().st_size < taille_min:
            print(f"Téléchargement de {nom}…", flush=True)
            urllib.request.urlretrieve(url, chemin)
        chemins.append(chemin)
    return chemins


def session_spark(nom: str = "SocialPulse"):
    """Session Spark locale qui lit le bucket MinIO en s3a://."""
    os.environ["JAVA_HOME"] = JAVA_HOME
    os.environ["PATH"] = str(Path(JAVA_HOME) / "bin") + os.pathsep + os.environ.get("PATH", "")
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    os.environ["SPARK_LOCAL_IP"] = "127.0.0.1"

    from pyspark.sql import SparkSession

    jars = ",".join(str(chemin) for chemin in jars_spark())
    return (
        SparkSession.builder.master("local[*]")
        .appName(nom)
        .config("spark.driver.memory", "2g")
        .config("spark.sql.shuffle.partitions", "4")
        .config("spark.driver.bindAddress", "127.0.0.1")
        .config("spark.ui.enabled", "false")
        .config("spark.jars", jars)
        .config("spark.driver.extraClassPath", jars.replace(",", ":"))
        .config("spark.executor.extraClassPath", jars.replace(",", ":"))
        .config("spark.hadoop.fs.s3a.endpoint", ENDPOINT)
        .config("spark.hadoop.fs.s3a.access.key", ACCESS_KEY)
        .config("spark.hadoop.fs.s3a.secret.key", SECRET_KEY)
        .config("spark.hadoop.fs.s3a.path.style.access", "true")
        .config("spark.hadoop.fs.s3a.connection.ssl.enabled", "false")
        .config("spark.hadoop.fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
        .config(
            "spark.hadoop.fs.s3a.aws.credentials.provider",
            "org.apache.hadoop.fs.s3a.SimpleAWSCredentialsProvider",
        )
        .config("spark.hadoop.fs.s3a.endpoint.region", REGION)
        .config("spark.hadoop.fs.s3a.input.stream.type", "classic")
        .config("spark.hadoop.fs.s3a.change.detection.mode", "none")
        .config("spark.hadoop.fs.s3a.committer.name", "directory")
        .config("spark.hadoop.fs.s3a.committer.magic.enabled", "false")
        .config(
            "spark.sql.sources.commitProtocolClass",
            "org.apache.spark.sql.execution.datasources.SQLHadoopMapReduceCommitProtocol",
        )
        .getOrCreate()
    )
