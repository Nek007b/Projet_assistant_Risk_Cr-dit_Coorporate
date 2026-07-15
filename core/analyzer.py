"""
core/analyzer.py
────────────────
Envoie les prompts à l'API Cohere et récupère le contenu
analysé pour chaque section du rapport de scoring crédit.
"""

import json
import time

import cohere

from config.settings import (
    COHERE_API_KEY,
    COHERE_MODEL,
    MAX_TOKENS,
    TEMPERATURE,
)
from core.prompt_builder import (
    construire_tous_les_prompts,
    construire_prompt_titre,
)


# ─────────────────────────────────────────────────────────
# Initialisation du client Cohere
# ─────────────────────────────────────────────────────────

client = cohere.Client(api_key=COHERE_API_KEY)


# ─────────────────────────────────────────────────────────
# Fonction principale
# ─────────────────────────────────────────────────────────

def analyser_document(texte_document: str) -> dict:
    """
    Envoie le dossier à Cohere section par section et
    retourne le contenu structuré du rapport de scoring.
    """
    print("🔄 Analyse du dossier en cours...")

    # Étape 1 : métadonnées
    metadonnees = _nettoyer_metadonnees(_extraire_metadonnees(texte_document))
    print(f"  ✓ Métadonnées : {metadonnees}")

    # Étape 2 : sections
    prompts           = construire_tous_les_prompts(texte_document)
    sections_generees = []

    for i, prompt_info in enumerate(prompts, 1):
        print(f"  🔄 Section {i}/{len(prompts)} : {prompt_info['titre_section']}...")
        contenu = _appeler_cohere(prompt_info["prompt"])
        sections_generees.append({
            "id":            prompt_info["id"],
            "ordre":         prompt_info["ordre"],
            "titre_section": prompt_info["titre_section"],
            "contenu":       contenu,
        })
        if i < len(prompts):
            time.sleep(0.5)

    print("✅ Analyse terminée — toutes les sections générées")

    return {
        "metadonnees": metadonnees,
        "sections":    sections_generees,
    }


# ─────────────────────────────────────────────────────────
# Fonctions internes
# ─────────────────────────────────────────────────────────

def _appeler_cohere(prompt: str) -> str:
    """Envoie un prompt à Cohere et retourne la réponse."""
    nb_tentatives = 3

    for tentative in range(nb_tentatives):
        try:
            reponse = client.chat(
                model=COHERE_MODEL,
                message=prompt,
                max_tokens=MAX_TOKENS,
                temperature=TEMPERATURE,
            )
            return reponse.text.strip()

        except Exception as e:
            erreur = str(e).lower()

            if "too many requests" in erreur or "rate" in erreur:
                print(f"    ⚠️  Limite API, attente 10s... (tentative {tentative + 1}/{nb_tentatives})")
                time.sleep(10)
            elif "unauthorized" in erreur or "api key" in erreur:
                raise Exception("❌ Clé API Cohere invalide. Vérifie le fichier .env")
            else:
                if tentative == nb_tentatives - 1:
                    raise Exception(f"❌ Échec API après {nb_tentatives} tentatives : {e}")
                print(f"    ⚠️  Erreur, nouvelle tentative... ({e})")
                time.sleep(3)

    return "{}"


def _extraire_metadonnees(texte_document: str) -> dict:
    """Extrait les métadonnées du dossier."""
    prompt = construire_prompt_titre(texte_document)
    try:
        reponse = _appeler_cohere(prompt)
        reponse = reponse.strip()
        if "```" in reponse:
            reponse = reponse.split("```")[1]
            if reponse.startswith("json"):
                reponse = reponse[4:]
        return json.loads(reponse)
    except Exception:
        return {
            "raison_sociale": "Entreprise inconnue",
            "ref_dossier":    "REF-INCONNU",
            "date_depot":     "Non renseigné",
            "montant":        "Non renseigné",
        }


def _nettoyer_metadonnees(meta: dict) -> dict:
    """S'assure qu'aucune valeur n'est None."""
    from datetime import datetime
    return {
        "raison_sociale": meta.get("raison_sociale") or "Entreprise",
        "ref_dossier":    meta.get("ref_dossier")    or "REF-INCONNU",
        "date_depot":     meta.get("date_depot")     or datetime.now().strftime("%d/%m/%Y"),
        "montant":        meta.get("montant")        or "Non renseigné",
    }