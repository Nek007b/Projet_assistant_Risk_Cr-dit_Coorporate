"""
tests/test_analyzer.py
───────────────────────
Tests unitaires pour core/analyzer.py
Vérifie la construction des prompts et la structure
des résultats sans appeler l'API réelle (tests hors-ligne).
"""

import sys
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.prompt_builder import (
    construire_tous_les_prompts,
    construire_prompt_section,
    construire_prompt_titre,
)


# ─────────────────────────────────────────────────────────
# Texte de test
# ─────────────────────────────────────────────────────────

TEXTE_TEST = """
Rapport Mensuel - Direction des Risques Bancaires
Mois : Fevrier 2025

Credits accordes : 165 dossiers — Montant : 9 800 000 FCFA
Credits refuses  : 45 dossiers  — Montant : 2 100 000 FCFA
Taux approbation : 78%

Repartition par type :
- Credit immobilier   : 55 dossiers
- Credit consommation : 90 dossiers
- Credit professionnel: 65 dossiers

Equipe A : 85 dossiers traites, 72 accordes
Equipe B : 75 dossiers traites, 61 accordes
Equipe C : 50 dossiers traites, 32 accordes

Motifs de refus :
- Capacite de remboursement insuffisante : 20 dossiers
- Dossier incomplet                      : 15 dossiers
- Garanties insuffisantes                : 10 dossiers

Points d action : renforcer le suivi des dossiers incomplets.
"""


# ─────────────────────────────────────────────────────────
# Tests prompt_builder
# ─────────────────────────────────────────────────────────

def test_construire_tous_les_prompts():
    """Test : génération de tous les prompts depuis le template."""
    prompts = construire_tous_les_prompts(TEXTE_TEST)

    assert isinstance(prompts, list), "Le résultat doit être une liste"
    assert len(prompts) == 5, f"Il doit y avoir 5 prompts, {len(prompts)} trouvés"

    ids_attendus = {
        "contexte_general",
        "analyse_resultats",
        "observations_equipes",
        "motifs_refus",
        "conclusion",
    }
    ids_obtenus = {p["id"] for p in prompts}
    assert ids_obtenus == ids_attendus, f"IDs incorrects : {ids_obtenus}"

    print("  ✅ test_construire_tous_les_prompts : OK")


def test_ordre_des_prompts():
    """Test : les prompts sont bien triés par ordre croissant."""
    prompts = construire_tous_les_prompts(TEXTE_TEST)
    ordres  = [p["ordre"] for p in prompts]

    assert ordres == sorted(ordres), "Les prompts doivent être triés par ordre"

    print("  ✅ test_ordre_des_prompts : OK")


def test_prompt_contient_texte_document():
    """Test : chaque prompt contient le texte du document."""
    prompts = construire_tous_les_prompts(TEXTE_TEST)

    for p in prompts:
        assert "Risques Bancaires" in p["prompt"], (
            f"Le prompt '{p['id']}' ne contient pas le texte du document"
        )

    print("  ✅ test_prompt_contient_texte_document : OK")


def test_prompt_section_invalide():
    """Test : une section inexistante lève une ValueError."""
    try:
        construire_prompt_section("section_inexistante", TEXTE_TEST)
        assert False, "Une ValueError aurait dû être levée"
    except ValueError as e:
        assert "introuvable" in str(e).lower() or "section" in str(e).lower()

    print("  ✅ test_prompt_section_invalide : OK")


def test_prompt_titre_format():
    """Test : le prompt titre demande bien un JSON en retour."""
    prompt = construire_prompt_titre(TEXTE_TEST)

    assert "JSON" in prompt, "Le prompt titre doit demander une réponse JSON"
    assert "mois" in prompt, "Le prompt titre doit demander le mois"
    assert "annee" in prompt, "Le prompt titre doit demander l'année"

    print("  ✅ test_prompt_titre_format : OK")


def test_prompt_non_vide():
    """Test : aucun prompt ne doit être vide."""
    prompts = construire_tous_les_prompts(TEXTE_TEST)

    for p in prompts:
        assert len(p["prompt"]) > 100, (
            f"Le prompt '{p['id']}' est trop court : {len(p['prompt'])} caractères"
        )

    print("  ✅ test_prompt_non_vide : OK")


def test_structure_resultat_analyzer():
    """
    Test : vérifie que la structure de sortie d'analyzer
    est correcte en simulant la réponse de Cohere.
    """
    # On simule la réponse de Cohere sans appeler l'API
    with patch("core.analyzer._appeler_cohere") as mock_cohere:

        # Réponse simulée pour les métadonnées
        mock_cohere.side_effect = [
            '{"mois": "Fevrier", "annee": "2025", "direction": "Direction des Risques Bancaires"}',
            "Contexte du mois de février 2025...",
            "142 crédits accordés, 58 refusés...",
            "Équipe A : bons résultats...",
            "Capacité insuffisante : 20 dossiers...",
            "Bilan positif du mois...",
        ]

        from core.analyzer import analyser_document
        resultat = analyser_document(TEXTE_TEST)

    # Vérifier la structure
    assert "metadonnees" in resultat, "Le résultat doit avoir une clé 'metadonnees'"
    assert "sections"    in resultat, "Le résultat doit avoir une clé 'sections'"

    meta = resultat["metadonnees"]
    assert "mois"      in meta, "Les métadonnées doivent avoir 'mois'"
    assert "annee"     in meta, "Les métadonnées doivent avoir 'annee'"
    assert "direction" in meta, "Les métadonnées doivent avoir 'direction'"

    sections = resultat["sections"]
    assert len(sections) == 5, f"Il doit y avoir 5 sections, {len(sections)} trouvées"

    for section in sections:
        assert "id"            in section, "Chaque section doit avoir un 'id'"
        assert "titre_section" in section, "Chaque section doit avoir un 'titre_section'"
        assert "contenu"       in section, "Chaque section doit avoir un 'contenu'"

    print("  ✅ test_structure_resultat_analyzer : OK")


# ─────────────────────────────────────────────────────────
# Lancement des tests
# ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("\n🧪 Tests — core/analyzer.py + core/prompt_builder.py")
    print("─" * 50)

    tests = [
        test_construire_tous_les_prompts,
        test_ordre_des_prompts,
        test_prompt_contient_texte_document,
        test_prompt_section_invalide,
        test_prompt_titre_format,
        test_prompt_non_vide,
        test_structure_resultat_analyzer,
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

    print("─" * 50)
    print(f"  Résultat : {reussis}/{len(tests)} tests réussis")

    if echoues > 0:
        sys.exit(1)