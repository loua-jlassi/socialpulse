"""Graphiques et schéma du pipeline pour le diaporama."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT = Path(__file__).resolve().parent / "images"
OUT.mkdir(parents=True, exist_ok=True)

NAVY = "#0F3A5F"
TEAL = "#0D7A6F"
INK = "#1F2937"
MUTED = "#6B7280"
RED = "#C0392B"
GRAY = "#7F8C8D"
GREEN = "#1E8449"
LIGHT = "#E8EEF4"


def boite(ax, x, y, w, h, titre, sous, face):
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        facecolor=face,
        edgecolor="none",
    )
    ax.add_patch(patch)
    ax.text(x + w / 2, y + h * 0.62, titre, ha="center", va="center", color="white", fontsize=11, fontweight="bold")
    ax.text(x + w / 2, y + h * 0.30, sous, ha="center", va="center", color="white", fontsize=8)


def fleche(ax, x1, x2, y):
    ax.annotate(
        "",
        xy=(x2, y),
        xytext=(x1, y),
        arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.6),
    )


def pipeline():
    fig, ax = plt.subplots(figsize=(12.2, 3.4), dpi=160)
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 3.4)
    ax.axis("off")
    fig.patch.set_facecolor("white")
    etapes = [
        (0.25, "Source", "JSONL Cardiff"),
        (2.55, "Bronze", "Parquet brut"),
        (4.85, "Silver", "Texte nettoyé"),
        (7.15, "Spark", "groupBy, reduceByKey"),
        (9.45, "Gold", "Comptages, mots"),
    ]
    for x, titre, sous in etapes:
        boite(ax, x, 1.7, 2.05, 1.15, titre, sous, NAVY if titre != "Spark" else TEAL)
    for i in range(4):
        fleche(ax, 0.25 + i * 2.3 + 2.08, 0.25 + (i + 1) * 2.3 - 0.02, 2.27)
    boite(ax, 2.55, 0.2, 2.7, 1.05, "Modèle", "TF-IDF + logistique", TEAL)
    boite(ax, 6.9, 0.2, 2.7, 1.05, "Réduction", "ACP + K-means", TEAL)
    ax.annotate("", xy=(3.9, 1.28), xytext=(5.87, 1.68), arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.4))
    ax.annotate("", xy=(8.25, 1.28), xytext=(5.87, 1.68), arrowprops=dict(arrowstyle="-|>", color=TEAL, lw=1.4))
    fig.tight_layout(pad=0.2)
    fig.savefig(OUT / "pipeline.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _virgule(valeur: float) -> str:
    return f"{valeur:.3f}".replace(".", ",")


def scores():
    """F1 par classe, lu dans le fichier écrit par l'entraînement."""
    racine = Path(__file__).resolve().parents[2]
    metriques = json.loads((racine / "modeles" / "metriques.json").read_text())
    ordre = [("fr", "Français"), ("en", "Anglais"), ("ar", "Arabe")]
    classes = ["Négatif", "Neutre", "Positif"]
    couleurs = {"Négatif": NAVY, "Neutre": RED, "Positif": TEAL}

    fig, ax = plt.subplots(figsize=(7.6, 4.5), dpi=160)
    x = list(range(len(ordre)))
    largeur = 0.24
    for indice, classe in enumerate(classes):
        valeurs = [
            metriques[code]["test"]["par_classe"][classe]["f1-score"] for code, _ in ordre
        ]
        decalage = (indice - 1) * largeur
        barres = ax.bar(
            [position + decalage for position in x],
            valeurs,
            largeur,
            label=classe,
            color=couleurs[classe],
        )
        for barre, valeur in zip(barres, valeurs):
            ax.text(
                barre.get_x() + barre.get_width() / 2,
                valeur + 0.012,
                _virgule(valeur),
                ha="center",
                va="bottom",
                color=INK,
                fontsize=8,
            )

    ax.axhline(1 / 3, color=MUTED, ls="--", lw=1.1, label="Hasard (0,333)")
    ax.set_xticks(
        x,
        [
            f"{nom}\nMacro-F1 {_virgule(metriques[code]['test']['macro_f1'])}"
            for code, nom in ordre
        ],
    )
    ax.set_ylim(0, 0.82)
    ax.set_ylabel("F1 sur le jeu de test")
    ax.legend(frameon=False, ncol=4, loc="upper right")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "scores.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def themes():
    noms = [
        "Écologie et énergie",
        "Biodiversité",
        "Climat",
        "Développement durable",
    ]
    tailles = [1364, 187, 184, 104]
    fig, ax = plt.subplots(figsize=(7.4, 3.8), dpi=160)
    couleurs = [NAVY, TEAL, "#1A5276", "#148F77"]
    ax.barh(noms[::-1], tailles[::-1], color=couleurs[::-1])
    for i, valeur in enumerate(tailles[::-1]):
        ax.text(valeur + 20, i, str(valeur), va="center", color=INK, fontsize=10)
    ax.set_xlim(0, 1700)
    ax.set_xlabel("Textes d'entraînement")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "themes_fr.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def repartition():
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=160)
    langues = ["Français", "Anglais", "Arabe"]
    ax.bar(langues, [3033, 3033, 3033], color=[NAVY, TEAL, "#1A5276"])
    ax.set_ylim(0, 4000)
    ax.set_ylabel("Textes")
    for i, valeur in enumerate([3033, 3033, 3033]):
        ax.text(i, valeur + 80, "3 033", ha="center", color=INK)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "langues.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    pipeline()
    scores()
    themes()
    repartition()
    print("images ok", OUT)
