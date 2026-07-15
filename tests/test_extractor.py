"""
tests/test_extractor.py
────────────────────────
Tests unitaires pour core/extractor.py
Vérifie l'extraction du texte depuis PDF et Word.
"""

import sys
import os
from pathlib import Path

# Ajouter le dossier racine au path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import fitz
from docx import Document
from core.extractor import (
    extraire_texte,
    decouper_en_chunks,
    obtenir_infos_document,
)

# ─────────────────────────────────────────────────────────
# Helpers — création de fichiers de test
# ─────────────────────────────────────────────────────────

def creer_pdf_test(chemin: Path, contenu: str) -> None:
    """Crée un PDF de test avec le contenu donné."""
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), contenu, fontsize=11)
    doc.save(str(chemin))
    doc.close()


def creer_word_test(chemin: Path, contenu: str) -> None:
    """Crée un Word de test avec le contenu donné."""
    doc = Document()
    for ligne in contenu.split("\n"):
        if ligne.strip():
            doc.add_paragraph(ligne)
    doc.save(str(chemin))


# ─────────────────────────────────────────────────────────
# Dossier temporaire pour les fichiers de test
# ─────────────────────────────────────────────────────────

DOSSIER_TEST = Path(__file__).parent / "fichiers_test"
DOSSIER_TEST.mkdir(exist_ok=True)

CONTENU_TEST = (
    "Rapport Mensuel - Direction des Risques Bancaires\n"
    "Mois : Janvier 2025\n\n"
    "Credits accordes : 142\n"
    "Credits refuses : 58\n"
    "Montant total : 12 500 000 FCFA\n"
    "Taux approbation : 71%\n\n"
    "Motifs de refus :\n"
    "- Capacite de remboursement insuffisante\n"
    "- Dossier incomplet\n"
    "- Garanties insuffisantes"
)


# ─────────────────────────────────────────────────────────
# Tests
# ─────────────────────────────────────────────────────────

def test_extraction_pdf():
    """Test : extraction du texte depuis un PDF."""
    chemin = DOSSIER_TEST / "test.pdf"
    creer_pdf_test(chemin, CONTENU_TEST)

    texte = extraire_texte(chemin)

    assert isinstance(texte, str), "Le texte doit être une chaîne"
    assert len(texte) > 0, "Le texte ne doit pas être vide"
    assert "Risques Bancaires" in texte, "Le contenu principal doit être présent"
    assert "142" in texte, "Les chiffres doivent être extraits"

    chemin.unlink()
    print("  ✅ test_extraction_pdf : OK")


def test_extraction_word():
    """Test : extraction du texte depuis un fichier Word."""
    chemin = DOSSIER_TEST / "test.docx"
    creer_word_test(chemin, CONTENU_TEST)

    texte = extraire_texte(chemin)

    assert isinstance(texte, str), "Le texte doit être une chaîne"
    assert len(texte) > 0, "Le texte ne doit pas être vide"
    assert "Risques Bancaires" in texte, "Le contenu principal doit être présent"

    chemin.unlink()
    print("  ✅ test_extraction_word : OK")


def test_extension_non_supportee():
    """Test : fichier avec extension non supportée."""
    chemin = DOSSIER_TEST / "test.txt"
    chemin.write_text("contenu test")

    try:
        extraire_texte(chemin)
        assert False, "Une ValueError aurait dû être levée"
    except ValueError as e:
        assert "non supportée" in str(e).lower() or "support" in str(e).lower()
    finally:
        chemin.unlink()

    print("  ✅ test_extension_non_supportee : OK")


def test_fichier_inexistant():
    """Test : fichier qui n'existe pas."""
    try:
        extraire_texte("/chemin/inexistant/fichier.pdf")
        assert False, "Une FileNotFoundError aurait dû être levée"
    except FileNotFoundError:
        pass

    print("  ✅ test_fichier_inexistant : OK")


def test_decoupage_chunks():
    """Test : découpage du texte en chunks."""
    texte_long = "Paragraphe de test.\n\n" * 100

    chunks = decouper_en_chunks(texte_long, taille=200)

    assert isinstance(chunks, list), "Le résultat doit être une liste"
    assert len(chunks) > 1, "Un long texte doit être découpé en plusieurs chunks"
    for chunk in chunks:
        assert len(chunk) <= 300, "Chaque chunk ne doit pas dépasser la taille max"

    print("  ✅ test_decoupage_chunks : OK")


def test_texte_court_pas_decoupe():
    """Test : un texte court ne doit pas être découpé."""
    texte_court = "Petit texte de test."

    chunks = decouper_en_chunks(texte_court, taille=8000)

    assert len(chunks) == 1, "Un texte court doit rester en un seul chunk"

    print("  ✅ test_texte_court_pas_decoupe : OK")


def test_infos_document_pdf():
    """Test : métadonnées d'un fichier PDF."""
    chemin = DOSSIER_TEST / "test_infos.pdf"
    creer_pdf_test(chemin, CONTENU_TEST)

    infos = obtenir_infos_document(chemin)

    assert infos["nom"] == "test_infos.pdf"
    assert infos["extension"] == ".pdf"
    assert infos["taille_ko"] > 0
    assert infos["nb_pages"] >= 1

    chemin.unlink()
    print("  ✅ test_infos_document_pdf : OK")


# ─────────────────────────────────────────────────────────
# Lancement des tests
# ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n🧪 Tests — core/extractor.py")
    print("─" * 40)

    tests = [
        test_extraction_pdf,
        test_extraction_word,
        test_extension_non_supportee,
        test_fichier_inexistant,
        test_decoupage_chunks,
        test_texte_court_pas_decoupe,
        test_infos_document_pdf,
    ]

    reussis  = 0
    echoues  = 0

    for test in tests:
        try:
            test()
            reussis += 1
        except Exception as e:
            print(f"  ❌ {test.__name__} : ÉCHEC — {e}")
            echoues += 1

    print("─" * 40)
    print(f"  Résultat : {reussis}/{len(tests)} tests réussis")

    # Nettoyage
    if DOSSIER_TEST.exists():
        import shutil
        shutil.rmtree(DOSSIER_TEST)

    if echoues > 0:
        sys.exit(1)