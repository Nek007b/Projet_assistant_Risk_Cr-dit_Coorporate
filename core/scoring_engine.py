"""
core/scoring_engine.py
───────────────────────
Moteur de calcul du score crédit sur 100 points.
Applique la grille de scoring par dimension et retourne
le score final, la décision et la justification chiffrée.
"""

import json
from pathlib import Path
from config.settings import TEMPLATE_PATH


def _charger_template() -> dict:
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def calculer_score(scores_dimensions: dict) -> dict:
    """
    Calcule le score final pondéré sur 100 points.

    Args:
        scores_dimensions : {
            "score_ratios_financiers":   75,
            "score_qualite_garanties":   80,
            "score_profil_qualitatif":   65,
            "score_tendance_financiere": 70,
        }

    Returns:
        {"score_final": 73, "decision": "...", "couleur": "...", "details": [...]}
    """
    template   = _charger_template()
    dimensions = template["scoring"]["dimensions"]
    bareme     = template["scoring"]["bareme_decision"]

    mapping = {
        "ratios_financiers":   "score_ratios_financiers",
        "qualite_garanties":   "score_qualite_garanties",
        "profil_qualitatif":   "score_profil_qualitatif",
        "tendance_financiere": "score_tendance_financiere",
    }

    details              = []
    score_total          = 0
    points_par_dimension = {}

    for dim in dimensions:
        cle       = mapping.get(dim["id"], "")
        score_100 = float(scores_dimensions.get(cle, 50))
        score_100 = max(0, min(100, score_100))

        points_obtenus  = round((score_100 / 100) * dim["poids"], 1)
        score_total    += points_obtenus

        details.append({
            "id":             dim["id"],
            "label":          dim["label"],
            "poids":          dim["poids"],
            "score_100":      round(score_100, 1),
            "points_obtenus": points_obtenus,
            "points_max":     dim["poids"],
        })
        points_par_dimension[dim["id"]] = {
            "score_100":      round(score_100, 1),
            "points_obtenus": points_obtenus,
            "points_max":     dim["poids"],
        }

    score_final = round(score_total)
    decision    = _determiner_decision(score_final, bareme)

    print(f"✓ Score calculé : {score_final}/100 — {decision['decision']}")

    return {
        "score_final":          score_final,
        "decision":             decision["decision"],
        "couleur":              decision["couleur"],
        "details":              details,
        "points_par_dimension": points_par_dimension,
    }


def evaluer_ratios_financiers(ratios: list) -> dict:
    """Évalue les ratios financiers et retourne un score sur 100."""
    if not ratios:
        return {"score": 50, "detail": []}

    scores_individuels = []
    for ratio in ratios:
        nom    = ratio.get("ratio", "").lower()
        val    = _extraire_valeur(ratio.get("2025", "0"))
        statut = ratio.get("statut_2025", "OK")

        if statut == "ALERTE":
            scores_individuels.append({"ratio": ratio.get("ratio"), "score": 20})
            continue

        score = _noter_ratio(nom, val)
        scores_individuels.append({
            "ratio":  ratio.get("ratio"),
            "valeur": ratio.get("2025"),
            "score":  score,
        })

    score_moyen = round(sum(s["score"] for s in scores_individuels) / len(scores_individuels))
    return {"score": score_moyen, "detail": scores_individuels}


def evaluer_garanties(garanties: list) -> dict:
    """Évalue la qualité des garanties proposées."""
    if not garanties:
        return {"score": 20, "detail": []}

    score  = 40
    detail = []

    for gar in garanties:
        type_gar = gar.get("type", "").lower()

        if any(k in type_gar for k in ["hypothèque", "hypotheque", "nantissement"]):
            bonus = 15
        elif any(k in type_gar for k in ["bpifrance", "caution institutionnel", "caution mutuelle"]):
            bonus = 12
        elif "caution personnelle" in type_gar:
            bonus = 5
        else:
            bonus = 8

        score += bonus
        detail.append({"type": gar.get("type"), "valeur": gar.get("valeur"), "bonus": bonus})

    return {"score": min(100, round(score)), "detail": detail}


def evaluer_profil_qualitatif(risques: list, anciennete: str = "") -> dict:
    """Évalue le profil qualitatif de l'entreprise."""
    if not risques:
        return {"score": 50, "detail": []}

    scores_risques = []
    for risque in risques:
        apprec = risque.get("appreciation", "MOYEN").upper()
        if "TRÈS FAIBLE" in apprec or "TRES FAIBLE" in apprec:
            score_risque = 95
        elif "FAIBLE" in apprec:
            score_risque = 80
        elif "MOYEN" in apprec or "MOYENNE" in apprec:
            score_risque = 55
        elif "FORT" in apprec or "ÉLEVÉ" in apprec or "ELEVE" in apprec:
            score_risque = 25
        else:
            score_risque = 50

        scores_risques.append({
            "facteur":      risque.get("facteur"),
            "appreciation": apprec,
            "score":        score_risque,
        })

    bonus_anciennete = 0
    try:
        ans = int(''.join(filter(str.isdigit, anciennete.split()[0] if anciennete else "0")))
        if ans >= 15:   bonus_anciennete = 10
        elif ans >= 10: bonus_anciennete = 7
        elif ans >= 5:  bonus_anciennete = 4
    except Exception:
        pass

    score_base  = round(sum(s["score"] for s in scores_risques) / len(scores_risques))
    score_final = min(100, score_base + bonus_anciennete)
    return {"score": score_final, "detail": scores_risques}


def evaluer_tendance(compte_resultat: list) -> dict:
    """Évalue la tendance financière sur 3 exercices."""
    if not compte_resultat:
        return {"score": 50, "detail": []}

    scores = []
    for ligne in compte_resultat:
        indicateur = ligne.get("indicateur", "").lower()
        if not any(k in indicateur for k in ["chiffre", "ebitda", "résultat net", "resultat net"]):
            continue

        val_2023 = _extraire_valeur(ligne.get("2023", "0"))
        val_2025 = _extraire_valeur(ligne.get("2025", "0"))

        if val_2023 <= 0:
            continue

        evolution = ((val_2025 - val_2023) / val_2023) * 100

        if evolution >= 20:   score = 90
        elif evolution >= 10: score = 75
        elif evolution >= 0:  score = 60
        elif evolution >= -10:score = 35
        else:                 score = 15

        scores.append({
            "indicateur": ligne.get("indicateur"),
            "evolution":  round(evolution, 1),
            "score":      score,
        })

    if not scores:
        return {"score": 50, "detail": []}

    return {"score": round(sum(s["score"] for s in scores) / len(scores)), "detail": scores}


def _noter_ratio(nom: str, valeur: float) -> int:
    """Attribue un score selon le nom et la valeur du ratio."""
    if "levier" in nom:
        if valeur <= 1.0: return 95
        if valeur <= 2.0: return 80
        if valeur <= 3.0: return 60
        if valeur <= 3.5: return 35
        return 10

    if "dscr" in nom or "couverture" in nom:
        if valeur >= 3.0: return 95
        if valeur >= 2.0: return 80
        if valeur >= 1.5: return 60
        if valeur >= 1.3: return 35
        return 10

    if "gearing" in nom:
        if valeur <= 30:  return 95
        if valeur <= 50:  return 80
        if valeur <= 75:  return 60
        if valeur <= 100: return 40
        return 15

    if "bfr" in nom:
        if valeur <= 30:  return 95
        if valeur <= 45:  return 80
        if valeur <= 60:  return 60
        if valeur <= 90:  return 35
        return 15

    if "marge" in nom and "ebitda" in nom:
        if valeur >= 20: return 95
        if valeur >= 15: return 80
        if valeur >= 10: return 60
        if valeur >= 5:  return 35
        return 15

    if "roe" in nom or "rentabilité" in nom:
        if valeur >= 20: return 95
        if valeur >= 15: return 80
        if valeur >= 10: return 60
        if valeur >= 5:  return 35
        return 15

    if "liquidité" in nom or "liquidite" in nom:
        if valeur >= 2.0: return 95
        if valeur >= 1.5: return 80
        if valeur >= 1.2: return 55
        if valeur >= 1.0: return 30
        return 10

    return 55


def _extraire_valeur(texte: str) -> float:
    """Extrait la valeur numérique d'une chaîne (ex: '2,40x', '61,7%', '1 850')."""
    try:
        n = str(texte).replace(" ", "").replace(",", ".").replace("x", "").replace("%", "").replace("j", "").replace("EUR", "").replace("k", "")
        return float(n)
    except (ValueError, AttributeError):
        return 0.0


def _determiner_decision(score: int, bareme: list) -> dict:
    """Retourne la décision et la couleur selon le score."""
    for tranche in bareme:
        if tranche["min"] <= score <= tranche["max"]:
            return tranche
    return {"decision": "NON DÉTERMINÉ", "couleur": "gris"}