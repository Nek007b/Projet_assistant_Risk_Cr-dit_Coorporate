"""
core/prompt_builder.py
──────────────────────
Construit les prompts envoyés à l'API Cohere pour chaque section
du rapport de scoring crédit, en s'appuyant sur structure_template.json.
"""

import json
from config.settings import TEMPLATE_PATH


def _charger_template() -> dict:
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def construire_prompt_section(id_section: str, texte_document: str) -> str:
    """
    Construit le prompt complet pour une section spécifique.
    """
    template = _charger_template()
    section  = _trouver_section(template, id_section)

    if not section:
        raise ValueError(
            f"Section '{id_section}' introuvable. "
            f"Disponibles : {_lister_ids_sections(template)}"
        )

    prompt = f"""Tu es un expert en analyse de risques crédit corporate dans une banque.
Tu analyses un dossier de demande de crédit d'entreprise et tu dois extraire des informations précises.

DOSSIER DE CRÉDIT :
───────────────────
{texte_document}
───────────────────

TÂCHE : {section['titre_section']}

INSTRUCTIONS PRÉCISES :
{section['prompt_instruction']}

RÈGLES ABSOLUES :
- Réponds UNIQUEMENT avec le JSON demandé, rien d'autre
- Pas de texte avant ou après le JSON
- Pas de balises markdown (pas de ```json)
- Si une valeur est absente du document, utilise "Non renseigné"
- Sois factuel et précis, utilise uniquement les données du document
"""
    return prompt


def construire_tous_les_prompts(texte_document: str) -> list:
    """
    Construit tous les prompts dans l'ordre défini par le template.
    """
    template = _charger_template()
    prompts  = []

    sections_triees = sorted(template["sections"], key=lambda s: s["ordre"])

    for section in sections_triees:
        if not section.get("inclure_dans_word", True):
            continue
        if section.get("contenu_fixe", False):
            continue

        prompt = construire_prompt_section(section["id"], texte_document)
        prompts.append({
            "id":            section["id"],
            "ordre":         section["ordre"],
            "titre_section": section["titre_section"],
            "prompt":        prompt,
        })

    print(f"✓ {len(prompts)} prompts construits")
    return prompts


def construire_prompt_titre(texte_document: str) -> str:
    """
    Prompt pour extraire les métadonnées de base du dossier.
    """
    extrait = texte_document[:1000]

    return f"""À partir de ce dossier de crédit corporate, extrais uniquement :
- La raison sociale de l'entreprise
- La référence du dossier
- La date de dépôt
- Le montant sollicité

Dossier :
{extrait}

Réponds UNIQUEMENT avec ce JSON exact, sans texte avant ou après :
{{"raison_sociale": "...", "ref_dossier": "...", "date_depot": "...", "montant": "..."}}

Si une information est absente, utilise null.
"""


def _trouver_section(template: dict, id_section: str) -> dict:
    for section in template["sections"]:
        if section["id"] == id_section:
            return section
    return None


def _lister_ids_sections(template: dict) -> list:
    return [s["id"] for s in template["sections"]]