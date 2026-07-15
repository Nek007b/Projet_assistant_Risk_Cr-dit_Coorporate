"""
tests/test_generator.py
────────────────────────
Tests unitaires pour core/generator.py
Vérifie que le fichier Word généré respecte la structure attendue.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from docx import Document
from core.generator import generer_rapport_word
from config.settings import OUTPUT_FOLDER


# ─────────────────────────────────────────────────────────
# Données de test simulées
# ─────────────────────────────────────────────────────────

RESULTAT_SIMULE = {
    "metadonnees": {
        "mois":      "Mars",
        "annee":     "2025",
        "direction": "Direction des Risques Bancaires",
    },
    "sections": [
        {
            "id":            "contexte_general",
            "ordre":         2,
            "titre_section": "Contexte Général",
            "contenu": (
                "Le mois de mars 2025 a enregistré une activité soutenue. "
                "Le volume global est en hausse de 5% par rapport au mois précédent."
            ),
        },
        {
            "id":            "analyse_resultats",
            "ordre":         3,
            "titre_section": "Analyse des Résultats",
            "contenu": (
                "Nombre total de dossiers : 210\n\n"
                "Crédits accordés : 155 dossiers — 9 200 000 FCFA\n"
                "Crédits refusés  : 55 dossiers  — 3 100 000 FCFA\n\n"
                "Taux d'approbation : 74%\n\n"
                "Répartition :\n"
                "- Crédit immobilier    : 60 dossiers\n"
                "- Crédit consommation  : 85 dossiers\n"
                "- Crédit professionnel : 65 dossiers"
            ),
        },
        {
            "id":            "observations_equipes",
            "ordre":         4,
            "titre_section": "Observations par Équipe",
            "contenu": (
                "Équipe A : 90 dossiers traités, 70 accordés. Bonne performance.\n\n"
                "Équipe B : 80 dossiers traités, 58 accordés. Légère baisse."
            ),
        },
        {
            "id":            "motifs_refus",
            "ordre":         5,
            "titre_section": "Motifs de Refus",
            "contenu": (
                "- Capacité de remboursement insuffisante : 25 dossiers\n"
                "- Dossier incomplet : 18 dossiers\n"
                "- Garanties insuffisantes : 12 dossiers"
            ),
        },
        {
            "id":            "conclusion",
            "ordre":         6,
            "titre_section": "Conclusion et Points d'Action",
            "contenu": (
                "Le mois de mars 2025 affiche des résultats satisfaisants "
                "avec un taux d'approbation de 74%.\n\n"
                "1. Renforcer la vérification des dossiers incomplets\n"
                "2. Suivre les équipes en baisse de performance\n"
                "3. Mettre à jour les critères de garanties"
            ),
        },
    ],
}


# ─────────────────────────────────────────────────────────
# Tests
# ─────────────────────────────────────────────────────────

def test_fichier_word_cree():
    """Test : le fichier Word est bien créé dans outputs/."""
    chemin = generer_rapport_word(RESULTAT_SIMULE)

    assert chemin.exists(), f"Le fichier Word n'a pas été créé : {chemin}"
    assert chemin.suffix == ".docx", "Le fichier doit avoir l'extension .docx"
    assert chemin.stat().st_size > 0, "Le fichier Word ne doit pas être vide"

    print("  ✅ test_fichier_word_cree : OK")
    return chemin


def test_nom_fichier_correct():
    """Test : le nom du fichier contient le mois et l'année."""
    chemin = generer_rapport_word(RESULTAT_SIMULE)

    assert "Mars" in chemin.name,  "Le nom doit contenir le mois"
    assert "2025" in chemin.name,  "Le nom doit contenir l'année"
    assert chemin.name.endswith(".docx"), "Le nom doit finir par .docx"

    print("  ✅ test_nom_fichier_correct : OK")
    return chemin


def test_contenu_sections_present():
    """Test : toutes les sections sont présentes dans le Word généré."""
    chemin = generer_rapport_word(RESULTAT_SIMULE)
    doc    = Document(str(chemin))

    # Récupérer tout le texte du document
    texte_complet = "\n".join(
        para.text for para in doc.paragraphs if para.text.strip()
    )

    titres_attendus = [
        "CONTEXTE GÉNÉRAL",
        "ANALYSE DES RÉSULTATS",
        "OBSERVATIONS PAR ÉQUIPE",
        "MOTIFS DE REFUS",
        "CONCLUSION ET POINTS D'ACTION",
    ]

    for titre in titres_attendus:
        assert titre in texte_complet.upper(), (
            f"Section manquante dans le Word : '{titre}'"
        )

    print("  ✅ test_contenu_sections_present : OK")
    return chemin


def test_page_titre_presente():
    """Test : la page de titre contient le mois, l'année et la direction."""
    chemin = generer_rapport_word(RESULTAT_SIMULE)
    doc    = Document(str(chemin))

    texte_complet = "\n".join(
        para.text for para in doc.paragraphs if para.text.strip()
    )

    assert "Mars"                         in texte_complet
    assert "2025"                         in texte_complet
    assert "Direction des Risques"        in texte_complet

    print("  ✅ test_page_titre_presente : OK")
    return chemin


def test_word_lisible():
    """Test : le fichier Word généré est lisible sans erreur."""
    chemin = generer_rapport_word(RESULTAT_SIMULE)

    try:
        doc  = Document(str(chemin))
        nb   = len([p for p in doc.paragraphs if p.text.strip()])
        assert nb > 10, f"Le document semble vide : {nb} paragraphes seulement"
    except Exception as e:
        assert False, f"Le fichier Word est corrompu : {e}"

    print("  ✅ test_word_lisible : OK")
    return chemin


def test_nettoyage_fichier_test():
    """Test de nettoyage — supprime les fichiers Word de test."""
    for fichier in OUTPUT_FOLDER.glob("rapport_Mars_2025.docx"):
        fichier.unlink()

    reste = list(OUTPUT_FOLDER.glob("rapport_Mars_2025.docx"))
    assert len(reste) == 0, "Le fichier de test n'a pas été supprimé"

    print("  ✅ test_nettoyage_fichier_test : OK")


# ─────────────────────────────────────────────────────────
# Lancement des tests
# ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n🧪 Tests — core/generator.py")
    print("─" * 40)

    tests = [
        test_fichier_word_cree,
        test_nom_fichier_correct,
        test_contenu_sections_present,
        test_page_titre_presente,
        test_word_lisible,
        test_nettoyage_fichier_test,
    ]

    reussis = 0
    echoues = 0

    for test in tests:
        try:
            test()
            reussis += 1
        except Exception as e:
            print(f"  ❌ {test.__name__} : ÉCHEC — {e}")
            echoues += 1

    print("─" * 40)
    print(f"  Résultat : {reussis}/{len(tests)} tests réussis")

    if echoues > 0:
        sys.exit(1)