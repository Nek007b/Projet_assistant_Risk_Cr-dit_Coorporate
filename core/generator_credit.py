"""
core/generator_credit.py
─────────────────────────
Rapport Word scoring crédit — 3 pages compactes
Page 1 : Identification + Score + Dimensions
Page 2 : Ratios + Risques qualitatifs + Garanties + Projections
Page 3 : Justification détaillée + Points forts/vigilance + Recommandations + Décision
"""

import json
import re
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from config.settings import TEMPLATE_PATH, OUTPUT_FOLDER
from core.scoring_engine import calculer_score

ROUGE_SG = RGBColor(0xE5, 0x0A, 0x30)
NOIR_SG  = RGBColor(0x1A, 0x1A, 0x1A)
VERT     = RGBColor(0x0F, 0x6E, 0x56)
ORANGE   = RGBColor(0xD9, 0x77, 0x06)
AMBER    = RGBColor(0x85, 0x4F, 0x0B)
ROUGE_AL = RGBColor(0xA3, 0x2D, 0x2D)
BLANC    = RGBColor(0xFF, 0xFF, 0xFF)
GRIS     = RGBColor(0x64, 0x74, 0x8B)


def _charger_template() -> dict:
    with open(TEMPLATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def generer_rapport_credit(resultat_analyse: dict) -> Path:
    template = _charger_template()
    mef      = template["mise_en_forme_word"]
    sections = {s["id"]: s for s in resultat_analyse["sections"]}

    page_garde   = _parser_json(sections.get("page_garde",         {}).get("contenu", "{}"))
    synthese     = _parser_json(sections.get("synthese_score",     {}).get("contenu", "{}"))
    fin          = _parser_json(sections.get("analyse_financiere", {}).get("contenu", "{}"))
    qual         = _parser_json(sections.get("analyse_qualitative",{}).get("contenu", "{}"))
    decision_sec = _parser_json(sections.get("decision_finale",    {}).get("contenu", "{}"))

    scoring = calculer_score({
        "score_ratios_financiers":   synthese.get("score_ratios_financiers",   60),
        "score_qualite_garanties":   synthese.get("score_qualite_garanties",   60),
        "score_profil_qualitatif":   synthese.get("score_profil_qualitatif",   60),
        "score_tendance_financiere": synthese.get("score_tendance_financiere", 60),
    })

    doc = Document()
    _configurer_document(doc, mef)

    _page1(doc, page_garde, scoring, mef)
    doc.add_page_break()
    _page2(doc, fin, qual, mef)
    doc.add_page_break()
    _page3(doc, scoring, decision_sec, page_garde, mef)

    _ajouter_numerotation(doc)

    raison = re.sub(r'[^\w]', '_', page_garde.get("raison_sociale", "entreprise"))
    ref    = page_garde.get("ref_dossier", "REF").replace("/", "-")
    chemin = OUTPUT_FOLDER / f"scoring_{raison}_{ref}.docx"
    doc.save(str(chemin))
    print(f"✅ Rapport crédit généré : {chemin}")
    return chemin


# ─────────────────────────────────────────────────────────
# PAGE 1 — Identification + Score + Dimensions
# ─────────────────────────────────────────────────────────

def _page1(doc, data: dict, scoring: dict, mef: dict):
    # Bandeau SG
    p = doc.add_paragraph()
    _fond_paragraphe(p, "E50A30")
    run = p.add_run("  SOCIÉTÉ GÉNÉRALE   |   Direction des Risques Corporate")
    run.font.color.rgb = BLANC
    run.font.bold = True
    run.font.size = Pt(11)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after  = Pt(3)

    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p2.add_run("RAPPORT DE SCORING CRÉDIT CORPORATE")
    r.font.bold = True
    r.font.size = Pt(13)
    r.font.color.rgb = NOIR_SG
    p2.paragraph_format.space_before = Pt(4)
    p2.paragraph_format.space_after  = Pt(1)

    p3 = doc.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = p3.add_run("Document Confidentiel — Usage Interne Uniquement")
    r2.font.size = Pt(7.5)
    r2.font.color.rgb = GRIS
    p3.paragraph_format.space_after = Pt(3)

    _ligne_separation(doc, "E50A30", epaisseur=2)

    # Fiche identité
    _titre_section(doc, "IDENTIFICATION DU DOSSIER", mef)

    # Formater la durée : "84 mois" → "84 mois (7 ans)"
    duree_brute = str(data.get("duree", "—"))
    duree_fmt   = _formater_duree(duree_brute)

    infos = [
        ("Entreprise",        data.get("raison_sociale", "—")),
        ("Forme juridique",   data.get("forme_juridique", "—")),
        ("Secteur",           data.get("secteur", "—")),
        ("Dirigeant",         data.get("dirigeant", "—")),
        ("Réf. Dossier",      data.get("ref_dossier", "—")),
        ("Date de dépôt",     data.get("date_depot", "—")),
        ("Montant sollicité", data.get("montant", "—")),
        ("Type de crédit",    data.get("type_credit", "—")),
        ("Durée",             duree_fmt),
        ("Taux d'intérêt",    data.get("taux", "—")),
        ("Objet du prêt",     data.get("objet", "—")),
    ]
    table = doc.add_table(rows=len(infos), cols=2)
    table.style = "Table Grid"
    for i, (label, valeur) in enumerate(infos):
        c0, c1 = table.cell(i, 0), table.cell(i, 1)
        c0.paragraphs[0].clear()
        c1.paragraphs[0].clear()
        r0 = c0.paragraphs[0].add_run(label)
        r0.font.bold = True
        r0.font.size = Pt(8)
        r0.font.color.rgb = ROUGE_SG
        r1 = c1.paragraphs[0].add_run(str(valeur))
        r1.font.size = Pt(8)
        if i % 2 == 0:
            _fond_cellule(c0, "F5F5F5")
            _fond_cellule(c1, "F5F5F5")
        _set_col_width(c0, 4.5)
        _set_col_width(c1, 12.5)

    # Score global
    couleur = _couleur_decision(scoring["couleur"])
    score   = scoring["score_final"]

    _titre_section(doc, "SCORE GLOBAL", mef)

    p_sc = doc.add_paragraph()
    p_sc.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sc.paragraph_format.space_before = Pt(2)
    p_sc.paragraph_format.space_after  = Pt(2)
    run_sc = p_sc.add_run(f"{score} / 100")
    run_sc.font.bold = True
    run_sc.font.size = Pt(28)
    run_sc.font.color.rgb = couleur

    p_dec = doc.add_paragraph()
    p_dec.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dec.paragraph_format.space_after = Pt(2)
    run_dec = p_dec.add_run(f"▶  {scoring['decision']}")
    run_dec.font.bold = True
    run_dec.font.size = Pt(11)
    run_dec.font.color.rgb = couleur

    _ajouter_jauge(doc, score)

    # Tableau dimensions
    _titre_section(doc, "DÉTAIL DU SCORING PAR DIMENSION", mef)
    entetes = ["Dimension", "Poids", "Score /100", "Points obtenus", "Points max"]
    nb_dim  = len(scoring["details"])
    table2  = doc.add_table(rows=1 + nb_dim + 1, cols=5)
    table2.style = "Table Grid"
    for j, h in enumerate(entetes):
        cell = table2.cell(0, j)
        cell.paragraphs[0].clear()
        run = cell.paragraphs[0].add_run(h)
        run.font.bold = True
        run.font.size = Pt(8)
        run.font.color.rgb = BLANC
        _fond_cellule(cell, "1A1A1A")
    for i, dim in enumerate(scoring["details"], 1):
        vals = [dim["label"], f"{dim['poids']}%",
                f"{dim['score_100']}/100", str(dim["points_obtenus"]), str(dim["points_max"])]
        for j, v in enumerate(vals):
            cell = table2.cell(i, j)
            cell.paragraphs[0].clear()
            run = cell.paragraphs[0].add_run(v)
            run.font.size = Pt(8)
            if i % 2 == 0:
                _fond_cellule(cell, "F5F5F5")
    # Ligne total
    t = nb_dim + 1
    total_pts = str(round(sum(d['points_obtenus'] for d in scoring['details']), 1))
    for j, v in enumerate(["TOTAL PONDÉRÉ", "100%", f"{score}/100", total_pts, "100"]):
        cell = table2.cell(t, j)
        cell.paragraphs[0].clear()
        run = cell.paragraphs[0].add_run(v)
        run.font.bold = True
        run.font.size = Pt(8)
        run.font.color.rgb = couleur
        _fond_cellule(cell, "F0FDF4")


# ─────────────────────────────────────────────────────────
# PAGE 2 — Ratios + Risques qualitatifs + Garanties + Projections
# ─────────────────────────────────────────────────────────

def _page2(doc, fin: dict, qual: dict, mef: dict):
    _titre_page(doc, "ANALYSE FINANCIÈRE ET QUALITATIVE")

    # Ratios clés
    ratios = fin.get("ratios", [])
    ratios_cles = ["levier", "dscr", "gearing", "bfr", "marge", "liquidit"]
    ratios_f = [r for r in ratios if any(k in r.get("ratio","").lower() for k in ratios_cles)]
    if ratios_f:
        _titre_section(doc, "RATIOS FINANCIERS CLÉS", mef)
        entetes = ["Ratio", "2023", "2024", "2025", "Seuil Alerte", "Statut"]
        table = doc.add_table(rows=1 + len(ratios_f), cols=6)
        table.style = "Table Grid"
        for j, h in enumerate(entetes):
            cell = table.cell(0, j)
            cell.paragraphs[0].clear()
            run = cell.paragraphs[0].add_run(h)
            run.font.bold = True
            run.font.size = Pt(8)
            run.font.color.rgb = BLANC
            _fond_cellule(cell, "1A1A1A")
        for i, ratio in enumerate(ratios_f, 1):
            vals = [ratio.get("ratio",""), ratio.get("2023",""), ratio.get("2024",""),
                    ratio.get("2025",""), ratio.get("seuil_alerte",""), ratio.get("statut_2025","")]
            for j, v in enumerate(vals):
                cell = table.cell(i, j)
                cell.paragraphs[0].clear()
                run = cell.paragraphs[0].add_run(str(v))
                run.font.size = Pt(8)
                if i % 2 == 0:
                    _fond_cellule(cell, "F5F5F5")
                if j == 5:
                    run.font.color.rgb = VERT if str(v) == "OK" else ROUGE_AL
                    run.font.bold = True

    # Risques qualitatifs
    risques = qual.get("risques_qualitatifs", [])
    if risques:
        _titre_section(doc, "RISQUES QUALITATIFS", mef)
        entetes = ["Facteur", "Appréciation", "Commentaire"]
        table = doc.add_table(rows=1 + len(risques), cols=3)
        table.style = "Table Grid"
        for j, h in enumerate(entetes):
            cell = table.cell(0, j)
            cell.paragraphs[0].clear()
            run = cell.paragraphs[0].add_run(h)
            run.font.bold = True
            run.font.size = Pt(8)
            run.font.color.rgb = BLANC
            _fond_cellule(cell, "1A1A1A")
        for i, r in enumerate(risques, 1):
            apprec = r.get("appreciation", "MOYEN").upper()
            vals   = [r.get("facteur",""), apprec, r.get("commentaire","")]
            for j, v in enumerate(vals):
                cell = table.cell(i, j)
                cell.paragraphs[0].clear()
                run = cell.paragraphs[0].add_run(str(v))
                run.font.size = Pt(8)
                if i % 2 == 0:
                    _fond_cellule(cell, "F5F5F5")
                if j == 1:
                    if "FAIBLE" in apprec: run.font.color.rgb = VERT
                    elif "MOYEN" in apprec: run.font.color.rgb = ORANGE
                    elif "FORT" in apprec:  run.font.color.rgb = ROUGE_AL
                    run.font.bold = True

    # Garanties
    garanties = qual.get("garanties", [])
    if garanties:
        _titre_section(doc, "SÛRETÉS ET GARANTIES PROPOSÉES", mef)
        entetes = ["Type de sûreté", "Description", "Valeur estimée"]
        table = doc.add_table(rows=1 + len(garanties), cols=3)
        table.style = "Table Grid"
        for j, h in enumerate(entetes):
            cell = table.cell(0, j)
            cell.paragraphs[0].clear()
            run = cell.paragraphs[0].add_run(h)
            run.font.bold = True
            run.font.size = Pt(8)
            run.font.color.rgb = BLANC
            _fond_cellule(cell, "1A1A1A")
        for i, g in enumerate(garanties, 1):
            vals = [g.get("type",""), g.get("description",""), g.get("valeur","")]
            for j, v in enumerate(vals):
                cell = table.cell(i, j)
                cell.paragraphs[0].clear()
                run = cell.paragraphs[0].add_run(str(v))
                run.font.size = Pt(8)
                if i % 2 == 0:
                    _fond_cellule(cell, "F5F5F5")

    # Projections
    projections = qual.get("projections", [])
    if projections:
        _titre_section(doc, "PROJECTIONS FINANCIÈRES (3 ANS)", mef)
        entetes = ["Indicateur", "An 1", "An 2", "An 3", "Hypothèses"]
        table = doc.add_table(rows=1 + len(projections), cols=5)
        table.style = "Table Grid"
        for j, h in enumerate(entetes):
            cell = table.cell(0, j)
            cell.paragraphs[0].clear()
            run = cell.paragraphs[0].add_run(h)
            run.font.bold = True
            run.font.size = Pt(8)
            run.font.color.rgb = BLANC
            _fond_cellule(cell, "1A1A1A")
        for i, p in enumerate(projections, 1):
            vals = [p.get("indicateur",""), p.get("annee_1",""),
                    p.get("annee_2",""), p.get("annee_3",""), p.get("hypothese","")]
            for j, v in enumerate(vals):
                cell = table.cell(i, j)
                cell.paragraphs[0].clear()
                run = cell.paragraphs[0].add_run(str(v))
                run.font.size = Pt(8)
                if i % 2 == 0:
                    _fond_cellule(cell, "F5F5F5")


# ─────────────────────────────────────────────────────────
# PAGE 3 — Justification + Points + Recommandations + Décision
# ─────────────────────────────────────────────────────────

def _page3(doc, scoring: dict, decision_sec: dict, page_garde: dict, mef: dict):
    _titre_page(doc, "JUSTIFICATION, RECOMMANDATIONS ET DÉCISION")

    couleur = _couleur_decision(scoring["couleur"])
    score   = scoring["score_final"]

    # Justification détaillée — utilise toujours le vrai score calculé
    _titre_section(doc, "JUSTIFICATION DÉTAILLÉE DU SCORE", mef)
    justification = str(decision_sec.get("justification_score", ""))

    # Remplacer tout score mentionné par l IA par le vrai score calculé
    import re as _re
    justification = _re.sub(r"\b\d{1,3}\s*/\s*100\b", f"{score}/100", justification)
    justification = _re.sub(
        r"\bscore\s+(?:de\s+|global\s+(?:de\s+)?|final\s+(?:de\s+)?)?\d{1,3}\b",
        f"score de {score}", justification, flags=_re.IGNORECASE
    )
    # Si trop court, générer une justification détaillée automatique
    if len(justification) < 100:
        justification = _justification_detaillee(score, scoring)
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run(justification)
    run.font.size = Pt(8.5)

    # Points forts détaillés
    _titre_section(doc, "POINTS FORTS", mef)
    forts = decision_sec.get("points_forts", [])[:3]
    if not forts:
        forts = _points_forts_standards(scoring)
    for point in forts:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after  = Pt(1)
        run_puce = p.add_run("✓  ")
        run_puce.font.bold = True
        run_puce.font.color.rgb = VERT
        run_puce.font.size = Pt(8.5)
        run_txt = p.add_run(str(point))
        run_txt.font.size = Pt(8.5)

    # Points de vigilance détaillés
    _titre_section(doc, "POINTS DE VIGILANCE", mef)
    vigilance = decision_sec.get("points_vigilance", [])[:3]
    if not vigilance:
        vigilance = _vigilance_standards(scoring)
    for point in vigilance:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after  = Pt(1)
        run_puce = p.add_run("⚠  ")
        run_puce.font.bold = True
        run_puce.font.color.rgb = ORANGE
        run_puce.font.size = Pt(8.5)
        run_txt = p.add_run(str(point))
        run_txt.font.size = Pt(8.5)

    # Recommandations bancaires
    _titre_section(doc, "RECOMMANDATIONS BANCAIRES", mef)
    recs = decision_sec.get("recommandations", [])[:3]
    if not recs:
        recs = _recommandations_standards(score, scoring)
    for i, rec in enumerate(recs, 1):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after  = Pt(2)
        run_num = p.add_run(f"{i}.  ")
        run_num.font.bold = True
        run_num.font.size = Pt(8.5)
        run_num.font.color.rgb = ROUGE_SG
        run_txt = p.add_run(str(rec))
        run_txt.font.size = Pt(8.5)

    # Conditions si nécessaire
    conditions = str(decision_sec.get("conditions_credit", ""))
    if conditions and "aucune" not in conditions.lower():
        _titre_section(doc, "CONDITIONS D'OCTROI", mef)
        p = doc.add_paragraph()
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(conditions)
        run.font.size = Pt(8.5)
        run.font.color.rgb = AMBER

    # Bloc décision finale
    _ligne_separation(doc, "E50A30", epaisseur=4)

    p_dt = doc.add_paragraph()
    p_dt.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_dt.paragraph_format.space_before = Pt(4)
    p_dt.paragraph_format.space_after  = Pt(2)
    run = p_dt.add_run("DÉCISION FINALE")
    run.font.bold = True
    run.font.size = Pt(10)
    run.font.color.rgb = NOIR_SG

    p_sf = doc.add_paragraph()
    p_sf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sf.paragraph_format.space_before = Pt(2)
    p_sf.paragraph_format.space_after  = Pt(2)
    run = p_sf.add_run(f"Score : {score} / 100")
    run.font.bold = True
    run.font.size = Pt(22)
    run.font.color.rgb = couleur

    p_av = doc.add_paragraph()
    p_av.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_av.paragraph_format.space_after = Pt(4)
    run = p_av.add_run(f"AVIS : {scoring['decision']}")
    run.font.bold = True
    run.font.size = Pt(12)
    run.font.color.rgb = couleur

    _ligne_separation(doc, "E50A30", epaisseur=4)

    # Pied de page
    raison = page_garde.get("raison_sociale", "")
    date   = datetime.now().strftime("%d/%m/%Y à %H:%M")
    p_sig  = doc.add_paragraph()
    p_sig.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sig.paragraph_format.space_before = Pt(4)
    run = p_sig.add_run(
        f"Dossier : {raison}   |   Analysé le : {date}\n"
        "Direction des Risques Corporate — SOCIÉTÉ GÉNÉRALE\n"
        "⚙️  Document généré automatiquement par l'Assistant IA — Strictement confidentiel"
    )
    run.font.size = Pt(7.5)
    run.font.color.rgb = GRIS


# ─────────────────────────────────────────────────────────
# Contenu de secours si l'IA ne génère pas assez de détails
# ─────────────────────────────────────────────────────────

def _justification_detaillee(score: int, scoring: dict) -> str:
    details = scoring.get("details", [])
    parties = []
    for d in details:
        s = d["score_100"]
        if s >= 80:
            niveau = "excellent"
        elif s >= 60:
            niveau = "satisfaisant"
        else:
            niveau = "insuffisant"
        parties.append(f"la dimension '{d['label']}' obtient un score {niveau} de {s}/100 ({d['points_obtenus']}/{d['points_max']} pts pondérés)")
    base = f"Le score global de {score}/100 s'explique comme suit : " + ", ".join(parties) + ". "
    if score >= 80:
        base += "L'ensemble des indicateurs financiers et qualitatifs confirme un profil de risque solide, avec des ratios bien au-dessus des seuils d'alerte et des garanties couvrant largement l'exposition."
    elif score >= 60:
        base += "Le profil présente des fondamentaux corrects mais certains points nécessitent une attention particulière avant l'octroi définitif du crédit."
    else:
        base += "Le profil de risque présente des fragilités importantes qui justifient une vigilance accrue ou un refus du dossier."
    return base


def _points_forts_standards(scoring: dict) -> list:
    forts = []
    for d in scoring.get("details", []):
        if d["score_100"] >= 75:
            forts.append(f"{d['label']} : score de {d['score_100']}/100 — dimension bien maîtrisée avec {d['points_obtenus']}/{d['points_max']} points pondérés obtenus.")
    return forts[:3] if forts else ["Profil financier globalement satisfaisant au regard des critères d'octroi."]


def _vigilance_standards(scoring: dict) -> list:
    vigilance = []
    for d in scoring.get("details", []):
        if d["score_100"] < 65:
            vigilance.append(f"{d['label']} : score de {d['score_100']}/100 — point faible à surveiller, seulement {d['points_obtenus']}/{d['points_max']} points pondérés obtenus.")
    return vigilance[:3] if vigilance else ["Maintenir une surveillance régulière des ratios financiers post-octroi."]


def _recommandations_standards(score: int, scoring: dict) -> list:
    if score >= 80:
        return [
            "Octroi recommandé sans condition — profil de risque solide confirmé par l'ensemble des ratios financiers et qualitatifs.",
            "Mettre en place un reporting semestriel des ratios clés (Levier, DSCR) pour assurer le suivi post-octroi et détecter toute dégradation.",
            "Proposer des produits complémentaires (couverture de taux, assurance crédit) pour optimiser la relation commerciale.",
        ]
    elif score >= 60:
        return [
            "Octroi conditionné au maintien des covenants financiers : Levier < 2,5x et DSCR > 1,5x pendant toute la durée du crédit.",
            "Exiger un reporting trimestriel des états financiers et programmer une visite annuelle de l'entreprise par le chargé de clientèle.",
            "Renforcer les garanties en sollicitant une caution institutionnelle (Bpifrance) à hauteur de 50% du montant accordé.",
        ]
    elif score >= 40:
        return [
            "Soumettre le dossier au Comité de Crédit supérieur — niveau de risque nécessitant une validation hiérarchique obligatoire.",
            "Exiger des garanties renforcées couvrant 120% du montant : hypothèque de premier rang ou nantissement sur actifs stratégiques.",
            "Réduire le montant accordé de 30% et raccourcir la durée à 36 mois maximum pour limiter l'exposition au risque.",
        ]
    else:
        return [
            "Refus du dossier recommandé — profil financier insuffisant au regard des critères d'octroi de la Direction des Risques.",
            "Informer l'entreprise des motifs précis de refus et proposer un plan d'accompagnement sur 12-18 mois avant nouveau dépôt.",
            "Orienter l'entreprise vers des dispositifs alternatifs : Bpifrance, microfinancement, fonds de garantie régionaux.",
        ]


# ─────────────────────────────────────────────────────────
# Utilitaires
# ─────────────────────────────────────────────────────────

def _formater_duree(duree: str) -> str:
    """Convertit '84 mois' en '84 mois (7 ans)'."""
    try:
        mois = int(''.join(filter(str.isdigit, duree.split()[0])))
        if mois > 0 and "an" not in duree.lower():
            ans  = mois // 12
            if ans > 0:
                return f"{mois} mois ({ans} an{'s' if ans > 1 else ''})"
        return duree
    except Exception:
        return duree


def _configurer_document(doc, mef):
    section = doc.sections[0]
    marge   = Cm(float(mef.get("marges_cm", 2.0)))
    section.top_margin    = marge
    section.bottom_margin = marge
    section.left_margin   = marge
    section.right_margin  = marge
    style = doc.styles["Normal"]
    style.font.name = mef.get("police", "Calibri")
    style.font.size = Pt(int(mef.get("taille_corps", 10)))


def _titre_page(doc, texte: str):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after  = Pt(4)
    run = p.add_run(texte)
    run.font.bold = True
    run.font.size = Pt(11)
    run.font.color.rgb = ROUGE_SG
    _ajouter_bordure_bas(p, "E50A30", taille=6)


def _titre_section(doc, texte: str, mef: dict):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after  = Pt(2)
    run = p.add_run(f"  {texte}")
    run.font.bold = True
    run.font.size = Pt(8.5)
    run.font.color.rgb = BLANC
    _fond_paragraphe(p, "1A1A1A")


def _ajouter_jauge(doc, score: int):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after  = Pt(2)
    tranches = [
        (0,  39,  "0-39 DÉFAVORABLE",          "A32D2D"),
        (40, 59,  "40-59 À SURVEILLER",         "854F0B"),
        (60, 79,  "60-79 FAV. SOUS CONDITIONS", "D97706"),
        (80, 100, "80-100 FAVORABLE",           "0F6E56"),
    ]
    for debut, fin_t, label, hex_c in tranches:
        run = p.add_run(f"  {label}  ")
        run.font.size = Pt(7.5)
        r, g, b = int(hex_c[0:2],16), int(hex_c[2:4],16), int(hex_c[4:6],16)
        run.font.color.rgb = RGBColor(r, g, b)
        if debut <= score <= fin_t:
            run.font.bold      = True
            run.font.underline = True


def _fond_paragraphe(para, hex_color: str):
    pPr = para._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_color)
    pPr.append(shd)


def _fond_cellule(cell, hex_color: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd  = OxmlElement("w:shd")
    shd.set(qn("w:val"),   "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"),  hex_color)
    tcPr.append(shd)


def _ligne_separation(doc, hex_color: str = "E50A30", epaisseur: int = 6):
    p    = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after  = Pt(2)
    pPr  = p._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bot  = OxmlElement("w:bottom")
    bot.set(qn("w:val"),   "single")
    bot.set(qn("w:sz"),    str(epaisseur))
    bot.set(qn("w:space"), "1")
    bot.set(qn("w:color"), hex_color)
    pBdr.append(bot)
    pPr.append(pBdr)


def _ajouter_bordure_bas(para, hex_color: str, taille: int = 6):
    pPr  = para._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bot  = OxmlElement("w:bottom")
    bot.set(qn("w:val"),   "single")
    bot.set(qn("w:sz"),    str(taille))
    bot.set(qn("w:space"), "1")
    bot.set(qn("w:color"), hex_color)
    pBdr.append(bot)
    pPr.append(pBdr)


def _ajouter_numerotation(doc):
    footer = doc.sections[0].footer
    p      = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for tag, txt in [("begin", None), (None, "PAGE"), ("end", None)]:
        fld = OxmlElement("w:fldChar" if tag else "w:instrText")
        if tag:
            fld.set(qn("w:fldCharType"), tag)
        else:
            fld.text = txt
        run._r.append(fld)


def _set_col_width(cell, largeur_cm: float):
    try:
        cell.width = Cm(largeur_cm)
    except Exception:
        pass


def _couleur_decision(couleur: str) -> RGBColor:
    return {"vert": VERT, "orange": ORANGE, "amber": AMBER, "rouge": ROUGE_AL}.get(couleur, GRIS)


def _parser_json(contenu: str) -> dict:
    try:
        texte = str(contenu).strip()
        if "```" in texte:
            texte = texte.split("```")[1]
            if texte.startswith("json"):
                texte = texte[4:]
        return json.loads(texte)
    except Exception:
        return {}