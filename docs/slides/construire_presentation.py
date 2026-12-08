"""Construit le diaporama SocialPulse (PowerPoint)."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Emu, Inches, Pt

BASE = Path(__file__).resolve().parent
IMAGES = BASE / "images"
SORTIE = BASE / "SocialPulse_presentation.pptx"

NAVY = RGBColor(0x0F, 0x3A, 0x5F)
TEAL = RGBColor(0x0D, 0x7A, 0x6F)
INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x4B, 0x55, 0x63)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CREAM = RGBColor(0xF4, 0xF7, 0xFB)
LINE = RGBColor(0xD5, 0xDE, 0xE8)

LARGEUR = Inches(13.333)
HAUTEUR = Inches(7.5)


def rgb(shape, couleur):
    shape.fill.solid()
    shape.fill.fore_color.rgb = couleur
    shape.line.fill.background()


def texte(slide, x, y, w, h, contenu, taille=18, gras=False, couleur=INK, align=PP_ALIGN.LEFT):
    boite = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    cadre = boite.text_frame
    cadre.word_wrap = True
    paragraphe = cadre.paragraphs[0]
    paragraphe.alignment = align
    run = paragraphe.add_run()
    run.text = contenu
    run.font.name = "Arial"
    run.font.size = Pt(taille)
    run.font.bold = gras
    run.font.color.rgb = couleur
    return boite


def puces(slide, x, y, w, h, lignes, taille=18):
    boite = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    cadre = boite.text_frame
    cadre.word_wrap = True
    for i, ligne in enumerate(lignes):
        paragraphe = cadre.paragraphs[0] if i == 0 else cadre.add_paragraph()
        paragraphe.alignment = PP_ALIGN.LEFT
        paragraphe.space_after = Pt(10)
        run = paragraphe.add_run()
        run.text = ligne
        run.font.name = "Arial"
        run.font.size = Pt(taille)
        run.font.color.rgb = INK
    return boite


def bandeau(slide, titre, numero, total):
    barre = slide.shapes.add_shape(1, Inches(0), Inches(0), LARGEUR, Inches(0.12))
    rgb(barre, TEAL)
    texte(slide, 0.55, 0.28, 10, 0.55, titre, 28, True, NAVY)
    texte(slide, 11.4, 7.05, 1.5, 0.3, f"{numero} / {total}", 12, False, MUTED, PP_ALIGN.RIGHT)


def carte(slide, x, y, w, h, titre, corps):
    fond = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    rgb(fond, CREAM)
    accent = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(0.08), Inches(h))
    rgb(accent, TEAL)
    texte(slide, x + 0.25, y + 0.18, w - 0.4, 0.4, titre, 16, True, NAVY)
    texte(slide, x + 0.25, y + 0.65, w - 0.4, h - 0.8, corps, 14, False, INK)


def nouvelle(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    fond = slide.shapes.add_shape(1, 0, 0, LARGEUR, HAUTEUR)
    rgb(fond, WHITE)
    return slide


def image_si(slide, nom, x, y, w):
    chemin = IMAGES / nom
    if chemin.exists():
        slide.shapes.add_picture(str(chemin), Inches(x), Inches(y), Inches(w))
        return True
    return False


def construire():
    total = 12
    prs = Presentation()
    prs.slide_width = LARGEUR
    prs.slide_height = HAUTEUR
    prs.slides._sldIdLst  # garde l'API chargée

    # 1. Titre
    slide = nouvelle(prs)
    bande = slide.shapes.add_shape(1, 0, 0, Inches(0.28), HAUTEUR)
    rgb(bande, NAVY)
    texte(slide, 0.8, 1.7, 11, 0.4, "FOUILLE DE DONNÉES MASSIVES  ·  MASTER IA  ·  M2", 14, True, TEAL)
    texte(slide, 0.8, 2.2, 11, 1.2, "SocialPulse", 60, True, NAVY)
    texte(
        slide,
        0.8,
        3.5,
        10,
        1.2,
        "Sentiment et thèmes dans des publications\nde réseaux sociaux, en français, anglais et arabe.",
        24,
        False,
        INK,
    )
    texte(slide, 0.8, 6.3, 10, 0.4, "Pipeline  ·  Spark  ·  ACP et K-means  ·  Streamlit", 16, False, MUTED)

    # 2. Sujet
    slide = nouvelle(prs)
    bandeau(slide, "Le sujet", 2, total)
    puces(
        slide,
        0.55,
        1.3,
        6.2,
        4.5,
        [
            "Publications courtes issues de Twitter.",
            "Trois langues : français, anglais, arabe.",
            "Deux questions : le sentiment, puis les thèmes.",
            "Texte libre, bruité, non structuré : une chaîne de fouille, pas un simple tableau.",
        ],
        20,
    )
    carte(slide, 7.2, 1.5, 5.4, 1.5, "Sentiment", "Négatif, neutre ou positif.\nUn modèle par langue.")
    carte(slide, 7.2, 3.3, 5.4, 1.5, "Thèmes", "K-means, 4 groupes.\nUne langue à la fois.")
    carte(slide, 7.2, 5.1, 5.4, 1.4, "Source", "Cardiff NLP\ntweet_sentiment_multilingual")

    # 3. 3V
    slide = nouvelle(prs)
    bandeau(slide, "Pourquoi c’est du big data : les 3 V", 3, total)
    carte(
        slide,
        0.5,
        1.5,
        4.0,
        4.8,
        "Volume",
        "9 099 tweets annotés sur cette machine.\n\nUn réseau social en produit bien plus. Cet extrait sert à mesurer le modèle. Le même Parquet et le même Spark lisent un fichier plus grand.",
    )
    carte(
        slide,
        4.7,
        1.5,
        4.0,
        4.8,
        "Vélocité",
        "Sur la plateforme, les messages arrivent en continu.\n\nIci le fichier est figé. L’ingestion exécutée est un batch. Un flux supposerait une API live.",
    )
    carte(
        slide,
        8.9,
        1.5,
        4.0,
        4.8,
        "Variété",
        "Texte libre, trois langues, trois classes.\n\nLe français parle d’écologie. L’anglais est de la conversation. L’arabe cite des personnes et des lieux.",
    )

    # 4. Question
    slide = nouvelle(prs)
    bandeau(slide, "Problématique", 4, total)
    fond = slide.shapes.add_shape(1, Inches(0.7), Inches(1.8), Inches(11.9), Inches(3.2))
    rgb(fond, CREAM)
    texte(
        slide,
        1.0,
        2.15,
        11.3,
        2.5,
        "Comment dégager l’opinion et les thèmes\nd’un corpus de publications courtes,\nmultilingues et non structurées ?",
        28,
        True,
        NAVY,
    )
    texte(
        slide,
        0.7,
        5.4,
        11.9,
        1.2,
        "Réponse : un lac dans MinIO (API S3), Spark pour les comptages,\nun modèle par langue, une ACP et un K-means, puis Streamlit.",
        20,
        False,
        INK,
    )

    # 5. Pipeline
    slide = nouvelle(prs)
    bandeau(slide, "Architecture exécutée", 5, total)
    image_si(slide, "pipeline.png", 0.4, 1.5, 12.5)
    texte(
        slide,
        0.55,
        6.15,
        12,
        0.8,
        "Batch, parce que la source est un dump. Stockage MinIO, API S3, bucket socialpulse. Spark lit s3a://socialpulse. Le calcul reste en local.",
        16,
        False,
        MUTED,
    )

    # 6. Données
    slide = nouvelle(prs)
    bandeau(slide, "Les données", 6, total)
    image_si(slide, "langues.png", 0.4, 1.4, 6.3)
    puces(
        slide,
        7.0,
        1.6,
        5.8,
        4.8,
        [
            "9 099 textes après nettoyage.",
            "0 texte vide retiré.",
            "Train 5 517 · validation 972 · test 2 610.",
            "1 011 textes par classe et par langue.",
            "Labels : 0 négatif, 1 neutre, 2 positif.",
            "Pas de date, pas d’auteur, pas de likes.",
        ],
        18,
    )

    # 7. Outils
    slide = nouvelle(prs)
    bandeau(slide, "Outils, et pourquoi ceux-là", 7, total)
    lignes = [
        ("Ingestion", "Python, batch", "Fichier figé, pas un flux."),
        ("Stockage", "MinIO, API S3", "Bucket socialpulse, Parquet bronze / silver / gold."),
        ("Traitement", "Spark 4.3, local[*]", "groupBy et reduceByKey. Java 21."),
        ("Fouille", "TF-IDF + logistique", "Un modèle par langue, test jamais vu."),
        ("Réduction", "ACP + K-means, k = 4", "Une langue à la fois."),
        ("Écran", "Streamlit et Plotly", "Lit les fichiers déjà calculés."),
    ]
    y = 1.35
    for nom, outil, pourquoi in lignes:
        fond = slide.shapes.add_shape(1, Inches(0.5), Inches(y), Inches(12.3), Inches(0.82))
        rgb(fond, CREAM)
        texte(slide, 0.7, y + 0.18, 2.3, 0.5, nom, 16, True, NAVY)
        texte(slide, 3.1, y + 0.18, 4.2, 0.5, outil, 16, True, INK)
        texte(slide, 7.4, y + 0.18, 5.1, 0.5, pourquoi, 16, False, MUTED)
        y += 0.9

    # 8. Scores
    slide = nouvelle(prs)
    bandeau(slide, "Modèles de sentiment, sur le test", 8, total)
    image_si(slide, "scores.png", 0.35, 1.35, 7.1)
    puces(
        slide,
        7.6,
        1.7,
        5.2,
        4.6,
        [
            "Hasard pour 3 classes : 0,333.",
            "Français : macro-F1 0,555.",
            "Anglais : macro-F1 0,488.",
            "Arabe : macro-F1 0,430.",
            "870 textes de test par langue, 290 par classe.",
            "Le neutre est le plus difficile en anglais et en arabe.",
        ],
        18,
    )

    # 9. Thèmes
    slide = nouvelle(prs)
    bandeau(slide, "Thèmes français, jeu d’entraînement", 9, total)
    image_si(slide, "acp_fr.png", 0.3, 1.4, 7.2)
    puces(
        slide,
        7.6,
        1.6,
        5.3,
        4.8,
        [
            "1 839 textes par langue.",
            "K-means dans l’espace TF-IDF.",
            "L’ACP ne sert qu’au graphique.",
            "Deux axes : 2,12 % de variance en français, 1,16 % en anglais, 2,06 % en arabe.",
            "L’anglais reste de la conversation. L’arabe fait ressortir des noms cités.",
        ],
        16,
    )

    # 10. Écran
    slide = nouvelle(prs)
    bandeau(slide, "Ce que l’écran montre", 10, total)
    image_si(slide, "ecran_accueil.png", 0.4, 1.05, 6.2)
    image_si(slide, "ecran_sentiments.png", 6.85, 1.05, 6.2)
    texte(
        slide,
        0.4,
        4.5,
        6.2,
        0.7,
        "Accueil : 9 099 textes, 3 langues, comptages Spark.",
        14,
        False,
        MUTED,
    )
    texte(
        slide,
        6.85,
        5.0,
        6.2,
        0.7,
        "Sentiments : français, texte saisi, prédit Négatif.",
        14,
        False,
        MUTED,
    )
    texte(
        slide,
        0.4,
        6.15,
        12.4,
        0.4,
        "Le même menu ouvre les thèmes, les tendances, les publications et le pipeline.",
        15,
        False,
        INK,
    )

    # 11. Démo
    slide = nouvelle(prs)
    bandeau(slide, "Démonstration, dans cet ordre", 11, total)
    etapes = [
        ("1", "MinIO puis Pipeline", "Bucket socialpulse, puis 9 099 lignes lues par Spark."),
        ("2", "Accueil", "Trois langues, barres à 1 011, scores de test."),
        ("3", "Tendances", "Français. Dire que le top vient de Spark."),
        ("4", "Thèmes", "Quatre thèmes, puis le nuage. 2,1 % de variance."),
        ("5", "Sentiment", "Taper une phrase sur l’écologie. Résultat : Négatif."),
        ("6", "Publications", "Chercher « éoliennes » pour montrer les textes."),
    ]
    for i, (num, titre, detail) in enumerate(etapes):
        col = i % 2
        row = i // 2
        x = 0.5 + col * 6.4
        y = 1.4 + row * 1.75
        pastille = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(0.7), Inches(0.7))
        rgb(pastille, NAVY if col == 0 else TEAL)
        texte(slide, x, y + 0.12, 0.7, 0.5, num, 20, True, WHITE, PP_ALIGN.CENTER)
        texte(slide, x + 0.9, y - 0.05, 5.2, 0.45, titre, 20, True, NAVY)
        texte(slide, x + 0.9, y + 0.45, 5.2, 0.8, detail, 15, False, INK)

    # 12. Fin
    slide = nouvelle(prs)
    bandeau(slide, "À retenir", 12, total)
    puces(
        slide,
        0.6,
        1.5,
        12,
        4.2,
        [
            "Un pipeline mesuré sur 9 099 tweets annotés, pas sur le débit entier d’un réseau.",
            "Ingestion en batch, parce que le fichier est figé.",
            "Le lac est dans MinIO, API S3. Spark lit ce bucket. Le calcul reste en local.",
            "Les trois modèles dépassent le hasard. Le français est le seul jeu où les thèmes sont nets.",
            "Phrase de démo : « Catastrophe écologique, les océans sont en danger. » → Négatif.",
        ],
        22,
    )

    prs.save(SORTIE)
    print(SORTIE)


if __name__ == "__main__":
    construire()
