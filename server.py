"""
server.py
─────────
Serveur Flask — point d'entrée de l'application.
Reçoit le fichier uploadé depuis l'interface web,
orchestre le traitement et retourne le rapport Word de scoring crédit.
"""

import os
from pathlib import Path

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename

from config.settings import (
    UPLOAD_FOLDER,
    OUTPUT_FOLDER,
    ALLOWED_EXTENSIONS,
    FLASK_PORT,
    DEBUG,
)
from core.extractor import extraire_texte, obtenir_infos_document
from core.analyzer  import analyser_document
from core.generator_credit import generer_rapport_credit


# ─────────────────────────────────────────────────────────
# Initialisation Flask
# ─────────────────────────────────────────────────────────

app = Flask(__name__)
CORS(app)

app.config["UPLOAD_FOLDER"]      = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 Mo max


# ─────────────────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "statut":  "ok",
        "message": "Assistant Scoring Crédit Corporate — Serveur opérationnel"
    })


@app.route("/analyser", methods=["POST"])
def analyser():
    """
    Route principale — reçoit le dossier PDF ou Word,
    lance l'analyse complète et retourne le rapport Word de scoring.
    """

    # ── Vérification du fichier ───────────────────────────
    if "fichier" not in request.files:
        return jsonify({"erreur": "Aucun fichier reçu."}), 400

    fichier = request.files["fichier"]

    if fichier.filename == "":
        return jsonify({"erreur": "Nom de fichier vide."}), 400

    extension = Path(fichier.filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "erreur": f"Format '{extension}' non supporté. Formats acceptés : PDF, DOCX"
        }), 400

    # ── Sauvegarde temporaire ─────────────────────────────
    nom_securise  = secure_filename(fichier.filename)
    chemin_upload = UPLOAD_FOLDER / nom_securise
    fichier.save(str(chemin_upload))

    try:
        # ── Étape 1 : Infos du document ───────────────────
        infos = obtenir_infos_document(chemin_upload)
        print(f"\n📄 Dossier reçu : {infos['nom']} "
              f"({infos['nb_pages']} pages, {infos['taille_ko']} Ko)")

        # ── Étape 2 : Extraction du texte ─────────────────
        print("📖 Extraction du texte...")
        texte = extraire_texte(chemin_upload)

        if not texte.strip():
            return jsonify({
                "erreur": "Impossible d'extraire le texte. "
                          "Vérifiez que le fichier n'est pas scanné ou protégé."
            }), 422

        # ── Étape 3 : Analyse IA ──────────────────────────
        print("🤖 Analyse du dossier par l'IA...")
        resultat = analyser_document(texte)

        # ── Étape 4 : Génération rapport scoring ──────────
        print("📊 Génération du rapport de scoring crédit...")
        chemin_word = generer_rapport_credit(resultat)

        # ── Étape 5 : Envoi du fichier ────────────────────
        return send_file(
            str(chemin_word),
            as_attachment=True,
            download_name=chemin_word.name,
            mimetype="application/vnd.openxmlformats-officedocument"
                     ".wordprocessingml.document"
        )

    except Exception as e:
        print(f"❌ Erreur : {e}")
        return jsonify({"erreur": str(e)}), 500

    finally:
        # ── Nettoyage fichier temporaire ──────────────────
        if chemin_upload.exists():
            chemin_upload.unlink()
            print(f"🗑️  Fichier temporaire supprimé : {nom_securise}")


@app.route("/infos", methods=["POST"])
def infos_fichier():
    """
    Retourne les métadonnées du fichier avant l'analyse complète.
    """
    if "fichier" not in request.files:
        return jsonify({"erreur": "Aucun fichier reçu."}), 400

    fichier      = request.files["fichier"]
    nom_securise = secure_filename(fichier.filename)
    chemin       = UPLOAD_FOLDER / nom_securise
    fichier.save(str(chemin))

    try:
        infos = obtenir_infos_document(chemin)
        return jsonify(infos)
    finally:
        if chemin.exists():
            chemin.unlink()


# ─────────────────────────────────────────────────────────
# Lancement
# ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 52)
    print("  Assistant Scoring Crédit Corporate")
    print("  Direction des Risques — Société Générale")
    print("=" * 52)
    print(f"  Serveur : http://localhost:{FLASK_PORT}")
    print(f"  Mode    : {'développement' if DEBUG else 'production'}")
    print("=" * 52)

    app.run(host="0.0.0.0", port=FLASK_PORT, debug=DEBUG)