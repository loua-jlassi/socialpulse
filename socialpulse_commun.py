"""Chemins, libellés et nettoyage partagés par le pipeline SocialPulse."""

from __future__ import annotations

import re
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_OFFICIAL = BASE / "data_official"
DATA_LAKE = BASE / "data_lake"
BRONZE = DATA_LAKE / "bronze"
SILVER = DATA_LAKE / "silver"
GOLD = DATA_LAKE / "gold"
MODELES = BASE / "modeles"

LANGUES = ("fr", "en", "ar")
SPLITS = ("train", "validation", "test")
LABELS = {0: "Négatif", 1: "Neutre", 2: "Positif"}
NOMS_LANGUES = {"fr": "Français", "en": "Anglais", "ar": "Arabe"}

JAVA_HOME = "/Library/Java/JavaVirtualMachines/temurin-21.jdk/Contents/Home"

STOPWORDS = {
    "fr": {
        "le", "la", "les", "un", "une", "des", "de", "du", "et", "ou", "en", "dans",
        "pour", "par", "sur", "avec", "ce", "ça", "cette", "ces", "je", "tu", "il",
        "elle", "nous", "vous", "ils", "elles", "est", "sont", "être", "avoir",
        "que", "qui", "quoi", "mais", "pas", "plus", "très", "au", "aux", "mon",
        "ma", "mes", "ton", "ta", "son", "sa", "on", "y", "se", "ne", "si", "comme",
        "http", "https", "www", "com", "user", "rt", "amp", "via",
    },
    "en": {
        "the", "a", "an", "and", "or", "of", "to", "in", "on", "for", "with", "at",
        "by", "from", "is", "are", "was", "were", "be", "this", "that", "it", "as",
        "we", "you", "they", "he", "she", "i", "my", "your", "our", "not", "but",
        "have", "has", "had", "do", "does", "did", "so", "if", "about", "just",
        "http", "https", "www", "com", "user", "rt", "amp", "via",
    },
    "ar": {
        "في", "من", "على", "إلى", "الى", "عن", "مع", "هذا", "هذه", "ذلك", "التي",
        "الذي", "هو", "هي", "أنا", "نحن", "هم", "كان", "كانت", "ما", "لا", "لم",
        "لن", "كل", "قد", "بعد", "قبل", "بين", "عند", "هناك", "هنا", "إن", "أن",
        "http", "https", "www", "com", "user", "rt", "amp", "via",
    },
}

ECHAPPEMENT = re.compile(r"\\u([0-9a-fA-F]{4})")
URL = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
MENTION = re.compile(r"@\w+")
ESPACES = re.compile(r"\s+")


def nettoyer_texte(texte: str) -> str:
    """Retire les URLs, les mentions et les échappements littéraux du corpus."""
    if not texte:
        return ""
    texte = ECHAPPEMENT.sub(lambda mot: chr(int(mot.group(1), 16)), texte)
    texte = URL.sub(" ", texte)
    texte = MENTION.sub(" ", texte)
    return ESPACES.sub(" ", texte).strip()

MOT = re.compile(r"[^\W\d_]{3,}", re.UNICODE)


def tokeniser(langue: str, texte: str) -> list[str]:
    """Découpe un texte en mots utiles pour le comptage et les thèmes."""
    if not texte:
        return []
    stops = STOPWORDS.get(langue, set())
    mots = []
    for mot in MOT.findall(texte.lower()):
        if mot in stops or mot.startswith("http"):
            continue
        mots.append(mot)
    return mots
