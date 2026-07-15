"""
core/extractor.py
─────────────────
Extrait le texte brut depuis un fichier PDF ou Word (.docx).
Retourne le texte nettoyé et découpé en chunks prêts pour l'API Cohere.
"""

import re
from pathlib import Path

import fitz  # PyMuPDF
from docx import Document

from config.settings import ALLOWED_EXTENSIONS, CHUNK_SIZE


# ─────────────────────────────────────────────────────────
# Fonctions principales
# ─────────────────────────────────────────────────────────

def extraire_texte(chemin_fichier: str | Path) -> str:
    """
    Point d'entrée principal.
    Détecte automatiquement le type de fichier et extrait le texte.

    Args:
        chemin_fichier : chemin vers le PDF ou Word uploadé

    Returns:
        Texte brut nettoyé du document complet

    Raises:
        ValueError : si l'extension du fichier n'est pas supportée
        FileNotFoundError : si le fichier n'existe pas
    """
    chemin = Path(chemin_fichier)

    if not chemin.exists():
        raise FileNotFoundError(f"Fichier introuvable : {chemin}")

    extension = chemin.suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Extension '{extension}' non supportée. "
            f"Formats acceptés : {', '.join(ALLOWED_EXTENSIONS)}"
        )

    if extension == ".pdf":
        texte = _extraire_depuis_pdf(chemin)
    elif extension in {".docx", ".doc"}:
        texte = _extraire_depuis_word(chemin)

    texte_nettoye = _nettoyer_texte(texte)

    print(f"✓ Extraction terminée — {len(texte_nettoye)} caractères extraits "
          f"depuis '{chemin.name}'")

    return texte_nettoye


def decouper_en_chunks(texte: str, taille: int = CHUNK_SIZE) -> list[str]:
    """
    Découpe le texte en morceaux pour éviter de dépasser
    la limite de contexte de l'API.

    Découpe aux sauts de paragraphe pour ne pas couper
    une phrase en plein milieu.

    Args:
        texte : texte complet du document
        taille : nombre max de caractères par chunk

    Returns:
        Liste de chunks de texte
    """
    if len(texte) <= taille:
        return [texte]

    chunks = []
    paragraphes = texte.split("\n\n")
    chunk_courant = ""

    for para in paragraphes:
        # Si ajouter ce paragraphe dépasse la taille max
        if len(chunk_courant) + len(para) > taille:
            if chunk_courant:
                chunks.append(chunk_courant.strip())
            chunk_courant = para
        else:
            chunk_courant += "\n\n" + para

    # Ajouter le dernier chunk restant
    if chunk_courant.strip():
        chunks.append(chunk_courant.strip())

    print(f"✓ Document découpé en {len(chunks)} chunk(s)")
    return chunks


def obtenir_infos_document(chemin_fichier: str | Path) -> dict:
    """
    Retourne les métadonnées du document (nombre de pages,
    taille, nom du fichier).

    Args:
        chemin_fichier : chemin vers le fichier

    Returns:
        Dictionnaire avec les infos du document
    """
    chemin = Path(chemin_fichier)
    extension = chemin.suffix.lower()
    infos = {
        "nom": chemin.name,
        "extension": extension,
        "taille_ko": round(chemin.stat().st_size / 1024, 1),
        "nb_pages": 0,
    }

    if extension == ".pdf":
        with fitz.open(str(chemin)) as doc:
            infos["nb_pages"] = doc.page_count

    elif extension in {".docx", ".doc"}:
        doc = Document(str(chemin))
        # Estimation : 1 page ≈ 40 lignes
        nb_lignes = sum(1 for p in doc.paragraphs if p.text.strip())
        infos["nb_pages"] = max(1, nb_lignes // 40)

    return infos


# ─────────────────────────────────────────────────────────
# Fonctions internes
# ─────────────────────────────────────────────────────────

def _extraire_depuis_pdf(chemin: Path) -> str:
    """Extrait tout le texte d'un fichier PDF page par page."""
    texte_complet = []

    with fitz.open(str(chemin)) as doc:
        nb_pages = doc.page_count
        print(f"  → PDF détecté : {nb_pages} pages")

        for num_page in range(nb_pages):
            page = doc[num_page]
            texte_page = page.get_text("text")

            if texte_page.strip():
                # Ajouter un marqueur de page pour garder la structure
                texte_complet.append(
                    f"\n--- Page {num_page + 1} ---\n{texte_page}"
                )

    return "\n".join(texte_complet)


def _extraire_depuis_word(chemin: Path) -> str:
    """Extrait tout le texte d'un fichier Word (.docx)."""
    doc = Document(str(chemin))
    texte_complet = []

    print(f"  → Word détecté : {len(doc.paragraphs)} paragraphes")

    for para in doc.paragraphs:
        if para.text.strip():
            texte_complet.append(para.text)

    # Extraire aussi le texte des tableaux
    for table in doc.tables:
        for row in table.rows:
            ligne_tableau = " | ".join(
                cell.text.strip()
                for cell in row.cells
                if cell.text.strip()
            )
            if ligne_tableau:
                texte_complet.append(ligne_tableau)

    return "\n\n".join(texte_complet)


def _nettoyer_texte(texte: str) -> str:
    """
    Nettoie le texte extrait :
    - Supprime les espaces multiples
    - Supprime les lignes vides en excès
    - Supprime les caractères spéciaux inutiles
    """
    # Remplacer les tabulations par des espaces
    texte = texte.replace("\t", " ")

    # Supprimer les espaces multiples sur une même ligne
    texte = re.sub(r" {2,}", " ", texte)

    # Supprimer les lignes vides en excès (max 2 sauts de ligne)
    texte = re.sub(r"\n{3,}", "\n\n", texte)

    # Supprimer les caractères de contrôle invisibles
    texte = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", texte)

    return texte.strip()
